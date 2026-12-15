#!/usr/bin/env python3
"""Verificaciones pendientes del artículo antes del envío a revista.

Se ejecuta desde la raíz de mutap-java, en el anfitrión (no necesita el contenedor),
sobre los artefactos de corrida en out/. Solo usa la biblioteca estándar, salvo el
subcomando `costo`, que requiere SciPy.

Subcomandos (cada uno resuelve una observación de la revisión):

  costo         Obs. 2  Wilcoxon pareado B frente a C por sujeto, con Holm y Â12.
  intervencion  Obs. 5  Tasa de intervención del agente crítico en la rejilla.
  determinismo  Obs. 8/9  Qué combinaciones sujeto-condición varían entre repeticiones.
  ronda0        Hallazgo  ¿La respuesta inicial es idéntica en A, B y C en la rejilla?
  barrido       Hallazgo  Barrido de términos de fuga sobre los critic_audit.md de la rejilla.
  contexto      Obs. 7  ¿Se truncaron prompts por num_ctx? ¿Cuánto del modelo está en GPU?

Ejemplos:
  python3 verificar_articulo.py determinismo --out out
  python3 verificar_articulo.py costo --csv costo_por_celda.csv
  python3 verificar_articulo.py contexto --out out --ollama http://localhost:11434

Los nombres de campo de los artefactos se tomaron de la documentación del repositorio
(meta.json, measurement.json, loop_result.json, llm_calls.jsonl, critic_calls.jsonl,
critic_audit.md). Si alguno difiere, el script lo dice en lugar de inventar un valor.
"""
import argparse, csv, hashlib, json, os, re, sys, urllib.request
from collections import defaultdict
from pathlib import Path

SUJETOS = [  # los 12 medibles con el modelo principal
    "LocaleUtils_toLocale", "ArrayUtils_insert", "Fraction_getReducedFraction",
    "StringUtils_stripStart", "CharSetUtils_squeeze", "PatternOptionBuilder_parsePattern",
    "DurationFormatUtils_formatDurationWords", "Conversion_intArrayToLong", "Base64_isBase64",
    "ExceptionUtils_removeCommonFrames", "ClassUtils_toClass", "InheritanceUtils_distance",
]
COND_DIR = {"A": "a-real", "B": "f4-real", "C": "c-real"}
MODELO = "qwen2.5-coder:14b"
SEMILLA = "20260728"


# ---------------------------------------------------------------- utilidades
def _json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None

def _jsonl(p):
    out = []
    try:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
    except FileNotFoundError:
        pass
    return out

def _valores(d):
    """Todos los valores escalares de un dict anidado, como cadenas."""
    if isinstance(d, dict):
        for v in d.values():
            yield from _valores(v)
    elif isinstance(d, list):
        for v in d:
            yield from _valores(v)
    elif d is not None:
        yield str(d)

def corridas(out, cond, desde=None, hasta=None):
    """Directorios de corrida de la rejilla principal: modelo y semilla filtrados desde meta.json."""
    base = Path(out) / COND_DIR[cond]
    for suj in SUJETOS:
        d = base / suj
        if not d.is_dir():
            continue
        for run in sorted(d.iterdir()):
            if not run.is_dir():
                continue
            if desde and run.name < desde:
                continue
            if hasta and run.name > hasta:
                continue
            meta = _json(run / "meta.json") or {}
            vals = set(_valores(meta))
            if MODELO not in vals:
                continue
            if not any(SEMILLA in v for v in vals):
                continue
            yield suj, run

def ms_de(run):
    m = _json(run / "measurement.json")
    if m is None:
        return None, "sin measurement.json"
    for k in ("eval_ms", "ms"):
        if k in m:
            return m[k], k
    lr = _json(run / "loop_result.json") or {}
    if "eval_ms" in lr:
        return lr["eval_ms"], "loop_result.eval_ms"
    return None, "campo ms no encontrado"


# ---------------------------------------------------------------- obs. 9 / 8
def cmd_determinismo(a):
    print("Combinaciones sujeto-condición de la rejilla principal (modelo y semilla filtrados)\n")
    total = variantes = 0
    for cond in "ABC":
        por = defaultdict(list)
        for suj, run in corridas(a.out, cond, a.desde, a.hasta):
            v, src = ms_de(run)
            por[suj].append((run.name, v))
        for suj in SUJETOS:
            reps = por.get(suj, [])
            medibles = [v for _, v in reps if v is not None]
            distintos = sorted({round(v, 6) for v in medibles})
            estado = "idénticas" if len(distintos) == 1 and len(medibles) >= 3 else (
                "VARÍA" if len(distintos) > 1 else f"{len(medibles)} medible(s)")
            if medibles:
                total += 1
            if len(distintos) > 1:
                variantes += 1
            print(f"  {cond}  {suj:42s} corridas={len(reps)} medibles={len(medibles)}  {distintos}  -> {estado}")
    print(f"\nCombinaciones con al menos una medición: {total}; con valores distintos entre repeticiones: {variantes}")
    print("Si aparecen más de 3 corridas por combinación, acotar con --desde/--hasta (nombre del directorio, p. ej. 20260729T000000Z).")


# ---------------------------------------------------------------- obs. 5
def cmd_intervencion(a):
    tasas = []
    for suj, run in corridas(a.out, "C", a.desde, a.hasta):
        filas = _jsonl(run / "critic_calls.jsonl")
        rondas = [f for f in filas if "n_accepted" in f or "n_proposals" in f]
        if not rondas:
            rondas = [f for f in _jsonl(run / "rounds.jsonl") if "n_accepted" in f]
        if not rondas:
            print(f"  {suj} {run.name}: sin campo n_accepted (revisar el formato)")
            continue
        con = sum(1 for f in rondas if (f.get("n_accepted") or 0) > 0)
        t = con / len(rondas)
        tasas.append(t)
        print(f"  {suj:42s} {run.name}  rondas={len(rondas)}  con aserción incorporada={con}  tasa={t:.2f}")
    if tasas:
        tasas.sort()
        print(f"\nCeldas de C: {len(tasas)}  media={sum(tasas)/len(tasas):.2f}  "
              f"mín={tasas[0]:.2f}  máx={tasas[-1]:.2f}  celdas con tasa 0={sum(t == 0 for t in tasas)}")


# ---------------------------------------------------------------- hallazgo: ronda 0
def _primera_respuesta(run):
    calls = _jsonl(run / "llm_calls.jsonl")
    for c in calls:
        if c.get("kind", "text") == "text" and c.get("response"):
            return c["response"]
    return None

def cmd_ronda0(a):
    for suj in SUJETOS:
        hashes = defaultdict(set)
        for cond in "ABC":
            for s, run in corridas(a.out, cond, a.desde, a.hasta):
                if s != suj:
                    continue
                r = _primera_respuesta(run)
                if r is not None:
                    hashes[cond].add(hashlib.md5(r.encode()).hexdigest()[:10])
        todos = set().union(*hashes.values()) if hashes else set()
        veredicto = "IDÉNTICA en A, B y C" if len(todos) == 1 and len(hashes) == 3 else "DIFIERE o incompleto"
        print(f"  {suj:42s} {dict((k, sorted(v)) for k, v in hashes.items())}  -> {veredicto}")


# ---------------------------------------------------------------- hallazgo: barrido
TERMINOS = ["actual", "observed", "returned", "but was", "expected:", "mutant", "mutated", "operator was"]

def cmd_barrido(a):
    n_arch = n_hits = 0
    for suj, run in corridas(a.out, "C", a.desde, a.hasta):
        p = run / "critic_audit.md"
        if not p.exists():
            continue
        n_arch += 1
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            low = line.lower()
            for t in TERMINOS:
                if t in low:
                    n_hits += 1
                    print(f"  {suj} {run.name}:{i} [{t}] {line.strip()[:160]}")
    print(f"\ncritic_audit.md revisados: {n_arch}; coincidencias: {n_hits} "
          "(cada una requiere lectura manual: 'returned' o 'actual' pueden ser semánticos)")


# ---------------------------------------------------------------- obs. 7
def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())

def cmd_contexto(a):
    largos = []
    for cond in "ABC":
        for suj, run in corridas(a.out, cond, a.desde, a.hasta):
            for f in ("llm_calls.jsonl", "critic_calls.jsonl"):
                for c in _jsonl(run / f):
                    sys_, pr = c.get("system") or "", c.get("prompt") or ""
                    if pr:
                        largos.append((len(sys_) + len(pr), cond, suj, run.name, sys_, pr))
    largos.sort(reverse=True)
    if not largos:
        print("No se encontraron prompts en llm_calls.jsonl / critic_calls.jsonl.")
        return
    print(f"Prompts registrados: {len(largos)}. Se prueban los {a.top} más largos.\n")
    for n, cond, suj, rn, sys_, pr in largos[: a.top]:
        msgs = ([{"role": "system", "content": sys_}] if sys_ else []) + [{"role": "user", "content": pr}]
        base = {"model": MODELO, "messages": msgs, "stream": False}
        r_def = _post(a.ollama + "/api/chat", {**base, "options": {"temperature": 0, "num_predict": 1}})
        r_big = _post(a.ollama + "/api/chat", {**base, "options": {"temperature": 0, "num_predict": 1, "num_ctx": 32768}})
        d, g = r_def.get("prompt_eval_count"), r_big.get("prompt_eval_count")
        flag = "TRUNCADO con el contexto por defecto" if (d and g and d < g) else "cabe"
        print(f"  {cond} {suj} {rn}: {n} caracteres; tokens con num_ctx por defecto={d}, con 32768={g} -> {flag}")
    try:
        ps = json.loads(urllib.request.urlopen(a.ollama + "/api/ps", timeout=30).read())
        for m in ps.get("models", []):
            size, vram = m.get("size") or 0, m.get("size_vram") or 0
            print(f"\nCargado: {m.get('name')}  total={size/2**30:.1f} GiB  en GPU={vram/2**30:.1f} GiB "
                  f"({100*vram/size:.0f} % GPU)" if size else "")
    except Exception as e:
        print(f"\n/api/ps no disponible: {e}")
    print("\nNota: si llm.py no fija options.num_ctx, la columna 'por defecto' es la que rigió en el experimento.")


# ---------------------------------------------------------------- obs. 2
def cmd_costo(a):
    from scipy.stats import wilcoxon  # noqa
    filas = list(csv.DictReader(open(a.csv, encoding="utf-8")))
    metricas = [("construccion_atrib", "invocaciones de construcción atribuibles"),
                ("tiempo_min", "tiempo transcurrido (min)"),
                ("tiempo_modelo_s", "tiempo de modelo (s)")]
    por = defaultdict(lambda: defaultdict(list))
    for f in filas:
        for k, _ in metricas:
            por[(f["sujeto"], f["condicion"].strip().upper())][k].append(float(f[k]))
    sujetos = sorted({s for s, c in por if c in ("B", "C") and (s, "B") in por and (s, "C") in por})
    print(f"Sujetos con B y C: {len(sujetos)} (unidad de análisis: media de las repeticiones por sujeto)\n")

    def a12(x, y):  # Vargha-Delaney: P(X > Y) + 0.5 P(X = Y)
        gt = sum(1 for xi in x for yi in y if xi > yi)
        eq = sum(1 for xi in x for yi in y if xi == yi)
        return (gt + 0.5 * eq) / (len(x) * len(y))

    res = []
    for k, nombre in metricas:
        b = [sum(por[(s, "B")][k]) / len(por[(s, "B")][k]) for s in sujetos]
        c = [sum(por[(s, "C")][k]) / len(por[(s, "C")][k]) for s in sujetos]
        w = wilcoxon(b, c, zero_method="wilcox", alternative="two-sided")
        menor = sum(1 for bi, ci in zip(b, c) if ci < bi)
        res.append([nombre, w.statistic, w.pvalue, a12(b, c), menor, len(sujetos)])
    # Holm sobre las tres métricas
    orden = sorted(range(len(res)), key=lambda i: res[i][2])
    m, prev = len(res), 0.0
    for r, i in enumerate(orden):
        adj = min(1.0, max(prev, (m - r) * res[i][2]))
        res[i].append(adj)
        prev = adj
    print(f"{'métrica':45s} {'W':>6s} {'p':>8s} {'p Holm':>8s} {'Â12=P(B>C)':>11s}  sujetos con C < B")
    for nombre, W, p, A, menor, n, ph in res:
        print(f"{nombre:45s} {W:6.1f} {p:8.4f} {ph:8.4f} {A:11.3f}  {menor}/{n}")
    print("\nPara el texto: W = estadístico; p = p de Holm; Â12 con dos decimales o tres, como en la Tabla de contrastes.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("determinismo", "intervencion", "ronda0", "barrido", "contexto"):
        s = sub.add_parser(name)
        s.add_argument("--out", default="out")
        s.add_argument("--desde", help="nombre mínimo de directorio de corrida, p. ej. 20260729T000000Z")
        s.add_argument("--hasta", help="nombre máximo de directorio de corrida")
        if name == "contexto":
            s.add_argument("--ollama", default="http://localhost:11434")
            s.add_argument("--top", type=int, default=5)
    s = sub.add_parser("costo")
    s.add_argument("--csv", required=True,
                   help="columnas: sujeto,condicion,repeticion,tiempo_min,construccion_atrib,tiempo_modelo_s")
    a = ap.parse_args()
    {"determinismo": cmd_determinismo, "intervencion": cmd_intervencion, "ronda0": cmd_ronda0,
     "barrido": cmd_barrido, "contexto": cmd_contexto, "costo": cmd_costo}[a.cmd](a)


if __name__ == "__main__":
    main()
