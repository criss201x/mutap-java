#!/usr/bin/env python3
"""Reproduce las tablas y contrastes del artículo a partir de los CSV de datos/.

No necesita out/, Docker ni el modelo: solo los archivos versionados en datos/.

    pip install numpy scipy
    python3 datos/reproducir_tablas.py

Salida, en el orden del artículo:
  Tabla 4  sujetos experimentales                  <- datos/sujetos_f7.csv
  Tabla 5  puntuación de mutación por condición    <- datos/qwen2.5-coder_14b/ms_por_sujeto.csv
  §3.1.3   Friedman, Wilcoxon + Holm, Â12, IC      <- ídem
  Tabla 6  composición de los conjuntos detectados <- datos/qwen2.5-coder_14b/meval_por_mutante.csv
  §3.1.4   tasa de intervención del crítico        <- datos/qwen2.5-coder_14b/celdas.csv
  Tabla 7  costo por celda y contraste de H0-4     <- ídem
"""
from __future__ import annotations

import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import friedmanchisquare, wilcoxon

DATOS = Path(__file__).resolve().parent
QWEN = DATOS / "qwen2.5-coder_14b"
SEMILLA_BOOTSTRAP = 2026     # remuestreo de percentiles del IC de la diferencia de medias
REPLICAS = 10_000


def leer(p: Path) -> list:
    return list(csv.DictReader(open(p, encoding="utf-8")))


def a12(x, y) -> float:
    """Vargha-Delaney: P(X > Y) + 0.5 P(X = Y)."""
    gt = sum(1 for a in x for b in y if a > b)
    eq = sum(1 for a in x for b in y if a == b)
    return (gt + 0.5 * eq) / (len(x) * len(y))


def holm(pvals: list) -> list:
    orden = sorted(range(len(pvals)), key=lambda i: pvals[i])
    ajust, prev = [0.0] * len(pvals), 0.0
    for r, i in enumerate(orden):
        prev = max(prev, min(1.0, (len(pvals) - r) * pvals[i]))
        ajust[i] = prev
    return ajust


def ic_bootstrap(d: np.ndarray) -> tuple:
    rng = np.random.default_rng(SEMILLA_BOOTSTRAP)
    medias = d[rng.integers(0, len(d), size=(REPLICAS, len(d)))].mean(axis=1)
    lo, hi = np.percentile(medias, [2.5, 97.5])
    return lo, hi


def tabla4() -> None:
    print("== Tabla 4. Sujetos experimentales ==")
    filas = leer(DATOS / "sujetos_f7.csv")
    for f in filas:
        print(f"  {f['proyecto']:20s} {f['clase']:22s} {f['metodo']:24s} {f['mutantes_generados']:>4s} "
              f"{f['mutantes_tras_filtrado']:>4s}  {'Sí' if f['medible_modelo_principal'] == 'True' else 'No'}")
    print(f"  Total: {sum(int(f['mutantes_generados']) for f in filas)} / "
          f"{sum(int(f['mutantes_tras_filtrado']) for f in filas)}; medibles "
          f"{sum(f['medible_modelo_principal'] == 'True' for f in filas)}/{len(filas)}\n")


def tabla5_y_contrastes() -> None:
    filas = [f for f in leer(QWEN / "ms_por_sujeto.csv") if f["sujeto_medible"] == "True"]
    sujetos = list(dict.fromkeys(f["sujeto"] for f in filas))
    m = {(f["sujeto"], f["condicion"]): float(f["media"]) for f in filas}
    A, B, C = (np.array([m[(s, c)] for s in sujetos]) for c in "ABC")

    print("== Tabla 5. Puntuación de mutación por condición (M_eval) ==")
    for s, a, b, c in zip(sujetos, A, B, C):
        print(f"  {s:42s} {a:.3f} {b:.3f} {c:.3f}")
    print(f"  {'Media (n = %d)' % len(sujetos):42s} {A.mean():.3f} {B.mean():.3f} {C.mean():.3f}")
    sens = [float(f["media_sensibilidad_solo_oraculo_valido"]) for f in filas
            if f["condicion"] == "A" and f["media_sensibilidad_solo_oraculo_valido"]]
    print(f"  Sensibilidad de A (solo repeticiones con oráculo válido, {len(sens)} sujetos): {st.mean(sens):.3f}")
    c_sin = [m[(s, 'C')] for s in sujetos if s != "PatternOptionBuilder.parsePattern"]
    print(f"  Media de C sin PatternOptionBuilder.parsePattern: {st.mean(c_sin):.3f}\n")

    print("== §3.1.3 Contrastes estadísticos ==")
    fr = friedmanchisquare(A, B, C)
    print(f"  Friedman: chi2(2) = {fr.statistic:.3f}; p = {fr.pvalue:.4f}")
    pares = [("B frente a A", B, A), ("C frente a A", C, A), ("B frente a C", B, C)]
    res = [(n, wilcoxon(x, y), a12(x, y), x - y) for n, x, y in pares]
    for (n, w, e, d), ph in zip(res, holm([w.pvalue for _, w, _, _ in res])):
        lo, hi = ic_bootstrap(d)
        print(f"  {n}: W = {w.statistic:.0f}; p Holm = {ph:.3f}; Â12 = {e:.3f}; "
              f"diferencia media = {d.mean():.3f}; IC 95 % [{lo:.3f}; {hi:.3f}]")
    d = B - C
    print(f"  B frente a C: {int((d > 0).sum())} favorables a B, {int((d < 0).sum())} a C, "
          f"{int((d == 0).sum())} empates; mediana de la diferencia = {np.median(d):.3f}\n")


def tabla6() -> None:
    print("== Tabla 6. Composición de los conjuntos detectados (última repetición con datos) ==")
    muertos = defaultdict(lambda: defaultdict(set))
    for f in leer(QWEN / "meval_por_mutante.csv"):
        if f["suite"] == "filtrada" and f["condicion"] in "BC" and f["veredicto"] == "KILLED":
            muertos[(f["sujeto"], f["condicion"])][int(f["repeticion"])].add(f["mutante"])
        elif f["condicion"] in "BC":
            muertos[(f["sujeto"], f["condicion"])].setdefault(int(f["repeticion"]), set())
    tot = [0, 0, 0]
    cruzado = {"última": 0, "unión": 0, "intersección": 0}
    for s in sorted({k[0] for k in muertos}):
        b, c = muertos[(s, "B")], muertos[(s, "C")]
        if not b or not c:
            continue
        ub, uc = b[max(b)], c[max(c)]
        sb, sc, ambos = len(ub - uc), len(uc - ub), len(ub & uc)
        rel = "cruzado" if sb and sc else "B ⊃ C" if sb else "C ⊃ B" if sc else "idénticos"
        tot = [tot[0] + sb, tot[1] + sc, tot[2] + ambos]
        print(f"  {s:42s} {rel:10s} {sb:3d} {sc:3d} {ambos:3d}")
        for modo, fb, fc in [("última", ub, uc), ("unión", set().union(*b.values()), set().union(*c.values())),
                             ("intersección", set.intersection(*b.values()), set.intersection(*c.values()))]:
            cruzado[modo] += bool(fb - fc) and bool(fc - fb)
    print(f"  Total {tot[0]} / {tot[1]} / {tot[2]}; patrón cruzado según agregación: {cruzado}\n")


def intervencion_y_tabla7() -> None:
    celdas = [f for f in leer(QWEN / "celdas.csv") if f["estado"] == "completada"]
    medibles = {f["sujeto"] for f in leer(QWEN / "ms_por_sujeto.csv") if f["sujeto_medible"] == "True"}
    celdas = [f for f in celdas if f["sujeto"] in medibles]

    tasas = [int(f["critico_rondas_con_incorporacion"]) / int(f["critico_rondas"])
             for f in celdas if f["condicion"] == "C" and f["critico_rondas"] not in ("", "0")]
    print("== §3.1.4 Tasa de intervención del agente crítico ==")
    print(f"  media por celda {st.mean(tasas):.2f}; mediana {st.median(tasas):.2f}; "
          f"rango {min(tasas):.2f}–{max(tasas):.2f}; celdas con 0: {sum(t == 0 for t in tasas)} de {len(tasas)}\n")

    print("== Tabla 7. Costo por celda (media ± desviación estándar) ==")
    metricas = [("minutos", "Tiempo transcurrido (min)"), ("llamadas_modelo", "Invocaciones al modelo"),
                ("tiempo_modelo_s", "Tiempo de modelo (s)"), ("rondas", "Rondas hasta la parada"),
                ("construccion_atrib", "Invocaciones de construcción atribuibles"),
                ("construccion_comun", "Invocaciones de construcción comunes")]
    for k, nombre in metricas:
        partes = []
        for c in "ABC":
            v = [float(f[k]) for f in celdas if f["condicion"] == c]
            partes.append(f"{st.mean(v):6.1f} ± {st.stdev(v):5.1f}")
        print(f"  {nombre:42s} " + " | ".join(partes))

    print("\n  Contraste de H0-4 (Wilcoxon pareado sobre la media por sujeto, Holm sobre tres métricas)")
    sujetos = sorted(medibles)
    def media(s, c, k):
        return st.mean(float(f[k]) for f in celdas if f["sujeto"] == s and f["condicion"] == c)
    filas = []
    for k, nombre in [("construccion_atrib", "construcción atribuible"), ("minutos", "tiempo transcurrido"),
                      ("tiempo_modelo_s", "tiempo de modelo")]:
        b = [media(s, "B", k) for s in sujetos]
        c = [media(s, "C", k) for s in sujetos]
        filas.append((nombre, wilcoxon(b, c), a12(b, c), sum(ci < bi for bi, ci in zip(b, c))))
    for (n, w, e, menos), ph in zip(filas, holm([w.pvalue for _, w, _, _ in filas])):
        print(f"  {n:24s} W = {w.statistic:4.0f}; p Holm = {ph:.4f}; Â12 = P(B > C) = {e:.2f}; "
              f"C < B en {menos}/{len(sujetos)} sujetos")


if __name__ == "__main__":
    tabla4()
    tabla5_y_contrastes()
    tabla6()
    intervencion_y_tabla7()
