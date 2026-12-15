#!/usr/bin/env python3
"""Exporta los datos de la rejilla F7 desde out/ a datos/, en formato versionable.

Se ejecuta desde la raíz del repositorio, en el anfitrión (solo biblioteca estándar):

    python3 datos/exportar.py            # requiere out/ con las corridas originales

Fuente de verdad: los ledgers de la rejilla (out/f7_grid_ledger*.json). Cada celda
se asocia a su directorio de corrida por la ruta que el propio ledger registra en su
`tail`, nunca filtrando por meta.json: algunos sujetos conservan corridas sembradas
ajenas a la rejilla (p. ej. la prueba de extremo a extremo de LocaleUtils).

Produce (ver datos/README.md para el diccionario de cada columna):

  datos/sujetos_f7.csv                     los 15 sujetos, con versión, etiqueta y commit
  datos/particion_f7.csv                   partición M_señal / M_eval de cada sujeto (semilla 20260728)
  datos/mutantes/<Sujeto>.json             conjunto congelado de mutantes (fuente de cada mutante y partición)
  datos/<modelo>/celdas.csv                una fila por celda planificada (135 qwen, 45 deepseek)
  datos/<modelo>/ms_por_sujeto.csv         medias por sujeto y condición (Tabla 5 para qwen)
  datos/<modelo>/meval_por_mutante.csv     veredicto de cada mutante de M_eval en cada corrida
  datos/<modelo>/invariante_regresion.csv  resultado del filtro del invariante de regresión (D6.3)
  datos/<modelo>/intentos_reemplazados.csv celdas ejecutadas en intentos previos y repetidas después
  datos/<modelo>/ledger/                   ledgers originales, sin modificar
  datos/<modelo>/corridas/                 artefactos de texto de cada corrida (prompts, respuestas,
                                           suites, mediciones), sin logs de Maven ni mutantes materializados
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import statistics
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "out"
DATOS = RAIZ / "datos"
SUJETOS = RAIZ / "mutap_java" / "subjects_f7.json"

RUTA = re.compile(r"/opt/mutap/out/((?:a-real|f4-real|c-real)/[^/\s]+/\d{8}T\d{6}Z)")
VERSION = {"commons-lang_3_8_1": "commons-lang 3.8.1", "commons-codec_1_11": "commons-codec 1.11",
           "commons-cli_1_4": "commons-cli 1.4", "commons-csv_1_5": "commons-csv 1.5"}

MODELOS = {
    "qwen2.5-coder_14b": {
        "final": "f7_grid_ledger.json",
        # Intentos cuyas celdas fallidas se repitieron después: (nombre, ledger)
        "previos": [("antes_de_corregir_reparacion_6c64591", "f7_grid_ledger_before_repair.json")],
    },
    "deepseek-coder-v2_16b": {
        "final": "f7_grid_ledger_deepseek-coder-v2_16b.json",
        "previos": [("intento1_preNormalize", "f7_grid_ledger_deepseek_INVALID_preNormalize.json"),
                    ("intento2_v2", "f7_grid_ledger_deepseek_INVALID_v2.json"),
                    ("intento3_v3_preAgranularity", "f7_grid_ledger_deepseek_INVALID_v3_preAgranularity.json")],
    },
}

# Lo que NO se exporta de cada corrida: logs de Maven (reconstruibles y voluminosos),
# los mutantes materializados (su fuente está en signal_set.json, campo mutated_method_src)
# y los directorios de medición por mutante (su veredicto está en measurement.json).
EXCLUIR_DIRS = {"mutants", "stillborn_check", "measure", "final_measure", "eval", "unfiltered"}
# signal_set.json es idéntico (mutantes y partición) en todas las corridas de un
# sujeto, de ambos modelos: se guarda una sola vez en datos/mutantes/ y se
# comprueba esa identidad al exportar (ver exportar_mutantes).
EXCLUIR_ARCHIVOS = {"signal_set.json"}


def _json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _jsonl(p: Path) -> list:
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _escribir_csv(ruta: Path, filas: list, campos: list | None = None) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = campos or list(filas[0])
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)


def _ruta_corrida(cell: dict) -> str | None:
    rutas = RUTA.findall(cell.get("tail", "") + "\n" + cell.get("err", ""))
    return rutas[-1] if rutas else None


def _error(cell: dict) -> str:
    """Última línea informativa del error de una celda fallida."""
    if cell.get("rc") == 0:
        return ""
    texto = (cell.get("err") or "") + "\n" + (cell.get("tail") or "")
    lineas = [l.strip() for l in texto.splitlines() if re.search(r"Error|Exception|error:", l)]
    return lineas[-1][:300] if lineas else ""


def copiar_corrida(rel: str, destino: Path) -> int:
    """Copia los artefactos de texto de una corrida. Devuelve el número de archivos."""
    origen = OUT / rel
    n = 0
    for p in origen.rglob("*"):
        if not p.is_file():
            continue
        partes = p.relative_to(origen).parts
        if (any(x in EXCLUIR_DIRS for x in partes[:-1]) or p.name.startswith("mvn-")
                or p.name in EXCLUIR_ARCHIVOS):
            continue
        d = destino / rel / p.relative_to(origen)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, d)
        n += 1
    return n


def fila_celda(key: str, cell: dict) -> dict:
    proyecto, sujeto, cond, rep = key.split("::")
    rel = _ruta_corrida(cell)
    d = OUT / rel if rel else None
    meas = _json(d / "measurement.json") if d else {}
    lr = _json(d / "loop_result.json") if d else {}
    val = meas.get("validity") or {}
    pm = meas.get("per_mutant") or {}
    llamadas = _jsonl(d / "llm_calls.jsonl") if d else []
    logs = list(d.rglob("mvn-*.log")) if d else []
    atrib = [p for p in logs if "stillborn_check" not in p.parts]
    critic = _jsonl(d / "critic_calls.jsonl") if (d and cond == "C") else []
    if cond == "A":
        rondas = 1
    elif cond == "B":
        rondas = len(_jsonl(d / "rounds.jsonl")) if d else None
    else:
        rondas = lr.get("n_rounds")
    ms = lr.get("eval_ms") if cond == "B" else meas.get("ms")
    ok = cell["rc"] == 0
    return {
        "proyecto": proyecto, "sujeto": sujeto, "condicion": cond, "repeticion": int(rep),
        "estado": "completada" if ok else "fallida", "rc": cell["rc"],
        "minutos": cell["minutes"], "finalizada_utc": cell["at"], "corrida": rel or "",
        "error": _error(cell),
        "ms_meval": ms,
        "ms_sin_filtro": meas.get("ms_unfiltered"),
        "suite_compilo": val.get("compiled"),
        "metodos_validos": len(val.get("valid_methods") or []) if val else "",
        "metodos_invalidos": len(val.get("invalid_methods") or []) if val else "",
        "tasa_violacion_invariante": val.get("violation_rate"),
        "meval_muertos": sum(v == "KILLED" for v in pm.values()) if pm else "",
        "meval_supervivientes": sum(v == "SURVIVED" for v in pm.values()) if pm else "",
        "meval_problematicos": sum(v == "PROBLEMATIC" for v in pm.values()) if pm else "",
        "llamadas_modelo": len(llamadas) if d else "",
        "tiempo_modelo_s": round(sum(float(c.get("elapsed_seconds") or 0) for c in llamadas), 3) if d else "",
        "rondas": rondas if ok else "",
        "construccion_comun": len(logs) - len(atrib) if d else "",
        "construccion_atrib": len(atrib) if d else "",
        "construccion_atrib_solo_compile": sum(1 for p in atrib if p.name == "mvn-compile.log") if d else "",
        "parada": lr.get("stop_reason", ""),
        "critico_rondas": len(critic) if cond == "C" else "",
        "critico_rondas_con_incorporacion": sum(1 for c in critic if int(c.get("n_accepted") or 0) > 0) if cond == "C" else "",
        "critico_propuestas": lr.get("n_proposed_total", "") if cond == "C" else "",
        "critico_aceptadas": lr.get("n_accepted_total", "") if cond == "C" else "",
    }


def valor_tabla5(f: dict) -> "float | None":
    """Regla del artículo (§3.1.2): una repetición cuya suite compiló y se ejecutó pero
    violó el invariante en todos sus métodos cuenta 0 (resultado observado, sin oráculo
    válido); una suite que no compiló o una celda fallida no aporta medición."""
    if f["estado"] != "completada":
        return None
    if f["ms_meval"] not in (None, ""):
        return float(f["ms_meval"])
    if f["suite_compilo"] is True and f["tasa_violacion_invariante"] == 1.0:
        return 0.0
    return None


def ms_por_sujeto(filas: list, sujetos: list) -> list:
    out = []
    medibles = []
    for s in sujetos:
        nombre = f"{s['class']}.{s['method']}"
        fila_s = {}
        for cond in "ABC":
            reps = sorted((f for f in filas if f["sujeto"] == nombre and f["condicion"] == cond),
                          key=lambda f: f["repeticion"])
            vals = [valor_tabla5(f) for f in reps]
            validos = [float(f["ms_meval"]) for f in reps if f["ms_meval"] not in (None, "")]
            medidos = [v for v in vals if v is not None]
            sin_oraculo = sum(1 for f, v in zip(reps, vals) if v == 0.0 and f["ms_meval"] in (None, ""))
            no_compilo = sum(1 for f in reps if f["estado"] == "completada" and f["suite_compilo"] is False)
            fila_s[cond] = {
                "sujeto": nombre, "condicion": cond,
                **{f"ms_rep{i}": ("" if v is None else round(v, 6)) for i, v in enumerate(vals, 1)},
                "repeticiones_completadas": sum(f["estado"] == "completada" for f in reps),
                "repeticiones_medidas": len(medidos),
                "repeticiones_sin_oraculo_valido": sin_oraculo,
                "repeticiones_suite_no_compilo": no_compilo,
                "media": round(statistics.mean(medidos), 6) if medidos else "",
                "media_sensibilidad_solo_oraculo_valido": round(statistics.mean(validos), 6) if validos else "",
                "varia_entre_repeticiones": len({round(v, 6) for v in medidos}) > 1 if medidos else "",
            }
        completo = all(fila_s[c]["media"] != "" for c in "ABC")
        for cond in "ABC":
            fila_s[cond]["sujeto_medible"] = completo
            out.append(fila_s[cond])
        if completo:
            medibles.append(nombre)
    for cond in "ABC":
        v = [r["media"] for r in out if r["condicion"] == cond and r["sujeto_medible"]]
        vs = [r["media_sensibilidad_solo_oraculo_valido"] for r in out
              if r["condicion"] == cond and r["sujeto_medible"] and r["media_sensibilidad_solo_oraculo_valido"] != ""]
        out.append({"sujeto": f"MEDIA (n = {len(v)})", "condicion": cond,
                    "media": round(statistics.mean(v), 6) if v else "",
                    "media_sensibilidad_solo_oraculo_valido": round(statistics.mean(vs), 6) if vs else "",
                    "sujeto_medible": ""})
    return out


def exportar_modelo(nombre: str, conf: dict, sujetos: list) -> dict:
    dest = DATOS / nombre
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "ledger").mkdir(parents=True)
    corridas = dest / "corridas"

    final = json.loads((OUT / conf["final"]).read_text(encoding="utf-8"))
    shutil.copy2(OUT / conf["final"], dest / "ledger" / conf["final"])

    filas = [fila_celda(k, v) for k, v in final["cells"].items()]
    n_arch = 0
    for f in filas:
        if f["corrida"]:
            n_arch += copiar_corrida(f["corrida"], corridas)
    _escribir_csv(dest / "celdas.csv", filas)
    _escribir_csv(dest / "ms_por_sujeto.csv", ms_por_sujeto(filas, sujetos),
                  ["sujeto", "condicion", "ms_rep1", "ms_rep2", "ms_rep3", "repeticiones_completadas",
                   "repeticiones_medidas", "repeticiones_sin_oraculo_valido", "repeticiones_suite_no_compilo",
                   "media", "media_sensibilidad_solo_oraculo_valido", "varia_entre_repeticiones", "sujeto_medible"])

    # Veredictos por mutante de M_eval e invariante de regresión, por corrida completada
    meval, inv = [], []
    for f in filas:
        if not f["corrida"]:
            continue
        d = OUT / f["corrida"]
        meas = _json(d / "measurement.json")
        part = (_json(d / "signal_set.json").get("partition") or {})
        eval_ids = set(part.get("eval_ids") or [])
        # Suite filtrada (la que se puntúa) y, si el filtro descartó algún método, la
        # suite completa sin filtrar, que el arnés mide aparte en unfiltered/ solo por
        # transparencia (measure_suite.py): nunca entra en la puntuación reportada.
        sin_filtro = {}
        for p in sorted((d / "unfiltered").glob("*/mutant-verdict.json")):
            v = _json(p)
            sin_filtro[v["mutant"]] = v["verdict"]
        for suite, veredictos in (("filtrada", meas.get("per_mutant") or {}), ("sin_filtro", sin_filtro)):
            for mid, verdicto in sorted(veredictos.items()):
                if eval_ids and mid not in eval_ids:
                    raise SystemExit(f"{f['corrida']}: {mid} medido pero fuera de M_eval")
                meval.append({"sujeto": f["sujeto"], "condicion": f["condicion"], "repeticion": f["repeticion"],
                              "corrida": f["corrida"], "suite": suite, "mutante": mid, "veredicto": verdicto})
        val = meas.get("validity") or {}
        if f["estado"] == "completada":
            inv.append({"sujeto": f["sujeto"], "condicion": f["condicion"], "repeticion": f["repeticion"],
                        "corrida": f["corrida"], "suite_compilo": val.get("compiled"),
                        "metodos_validos": ";".join(val.get("valid_methods") or []),
                        "metodos_invalidos": ";".join(val.get("invalid_methods") or []),
                        "tasa_violacion": val.get("violation_rate"),
                        "error_infraestructura": val.get("infra_error") or "",
                        "ms_meval": f["ms_meval"], "ms_sin_filtro": meas.get("ms_unfiltered")})
    _escribir_csv(dest / "meval_por_mutante.csv", meval)
    _escribir_csv(dest / "invariante_regresion.csv", inv)

    # Intentos previos: celdas ejecutadas antes y repetidas en el ledger final
    rep = []
    for etiqueta, archivo in conf["previos"]:
        shutil.copy2(OUT / archivo, dest / "ledger" / archivo)
        previo = json.loads((OUT / archivo).read_text(encoding="utf-8"))["cells"]
        for k, v in previo.items():
            nuevo = final["cells"].get(k)
            if nuevo is not None and nuevo.get("at") == v.get("at"):
                continue  # la misma ejecución, conservada en el ledger final
            rel = _ruta_corrida(v)
            if rel and (OUT / rel).is_dir():
                n_arch += copiar_corrida(rel, corridas)
            proyecto, sujeto, cond, r = k.split("::")
            rep.append({"intento": etiqueta, "sujeto": sujeto, "condicion": cond, "repeticion": int(r),
                        "rc": v["rc"], "minutos": v["minutes"], "finalizada_utc": v["at"],
                        "corrida": rel or "", "error": _error(v),
                        "reemplazada_por": _ruta_corrida(nuevo) if nuevo else "",
                        "rc_en_ledger_final": nuevo["rc"] if nuevo else ""})
    if rep:
        _escribir_csv(dest / "intentos_reemplazados.csv", rep)
    return {"celdas": len(filas), "completadas": sum(f["estado"] == "completada" for f in filas),
            "intentos_reemplazados": len(rep), "archivos_corrida": n_arch}


def exportar_sujetos_y_particion(sujetos_json: dict) -> int:
    prov = sujetos_json["provenance"]
    medibles = {r["sujeto"] for r in csv.DictReader(open(DATOS / "qwen2.5-coder_14b" / "ms_por_sujeto.csv",
                                                         encoding="utf-8")) if r["sujeto_medible"] == "True"}
    filas, part = [], []
    final = json.loads((OUT / MODELOS["qwen2.5-coder_14b"]["final"]).read_text(encoding="utf-8"))["cells"]
    for s in sujetos_json["subjects"]:
        nombre = f"{s['class']}.{s['method']}"
        # La partición se toma de todas las corridas del sujeto y se exige que coincida
        particiones = set()
        conjunto = None
        for k, v in final.items():
            if k.split("::")[1] != nombre:
                continue
            rel = _ruta_corrida(v)
            ss = _json(OUT / rel / "signal_set.json") if rel else {}
            if ss.get("partition"):
                p = ss["partition"]
                particiones.add((p["seed"], tuple(sorted(p["signal_ids"])), tuple(sorted(p["eval_ids"]))))
                conjunto = ss
        if len(particiones) != 1:
            raise SystemExit(f"{nombre}: {len(particiones)} particiones distintas entre corridas")
        seed, sig, ev = particiones.pop()
        filas.append({
            "proyecto": VERSION[s["subject"]], "etiqueta_git": prov[s["subject"]]["tag"],
            "commit": prov[s["subject"]]["commit"], "paquete": s["package"], "clase": s["class"],
            "metodo": s["method"], "sentencia": s["statement"],
            "mutantes_generados": s["raw_mutants"], "mutantes_tras_filtrado": s["n_signal_set"],
            "n_m_senal": len(sig), "n_m_eval": len(ev), "semilla_particion": seed,
            "ms_a_cribado": s.get("ms_a"), "criterio_admision": s.get("admission"),
            "medible_modelo_principal": nombre in medibles,
        })
        for m in conjunto["mutants"]:
            part.append({"sujeto": nombre, "mutante": m["id"], "operador": m["operator"], "linea": m["line"],
                         "original": m["original"], "mutado": m["mutated"],
                         "mitad": "M_eval" if m["id"] in ev else ("M_senal" if m["id"] in sig else "?"),
                         "semilla": seed})
    _escribir_csv(DATOS / "sujetos_f7.csv", filas)
    _escribir_csv(DATOS / "particion_f7.csv", part)
    return len(filas)


def exportar_mutantes() -> int:
    """Un signal_set.json por sujeto, tras verificar que coincide en todas las corridas
    de los ledgers finales y previos de ambos modelos (salvo los campos propios de la
    corrida: fecha de generación y ruta del directorio)."""
    dest = DATOS / "mutantes"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    vistos: dict = {}
    for conf in MODELOS.values():
        for archivo in [conf["final"]] + [a for _, a in conf["previos"]]:
            for k, v in json.loads((OUT / archivo).read_text(encoding="utf-8"))["cells"].items():
                rel = _ruta_corrida(v)
                ss = _json(OUT / rel / "signal_set.json") if rel else {}
                if not ss:
                    continue
                contenido = {k2: v2 for k2, v2 in ss.items() if k2 not in ("generated_at", "mutants_dir")}
                nombre = rel.split("/")[1]
                if nombre in vistos and vistos[nombre] != contenido:
                    raise SystemExit(f"{nombre}: el conjunto de mutantes difiere en {rel}")
                vistos[nombre] = contenido
    for nombre, contenido in sorted(vistos.items()):
        (dest / f"{nombre}.json").write_text(json.dumps(contenido, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    return len(vistos)


def main() -> int:
    if not OUT.is_dir():
        print("No existe out/: este script exporta desde las corridas originales.", file=sys.stderr)
        return 1
    sujetos_json = json.loads(SUJETOS.read_text(encoding="utf-8"))
    for nombre, conf in MODELOS.items():
        r = exportar_modelo(nombre, conf, sujetos_json["subjects"])
        print(f"{nombre}: {r}")
    print(f"sujetos: {exportar_sujetos_y_particion(sujetos_json)}")
    print(f"conjuntos de mutantes: {exportar_mutantes()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
