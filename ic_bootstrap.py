"""
Intervalos de confianza por remuestreo (bootstrap percentil) para los contrastes
de la puntuacion de mutacion del Estudio 3.

Unidad de analisis: el sujeto (n = 12), con la media de sus tres repeticiones.
Datos: medias por sujeto de la Tabla 5 del articulo (mitad de evaluacion, M_eval).
Procedimiento: remuestreo con reemplazo de las 12 diferencias pareadas,
10 000 replicas, intervalo percentil al 95 %, semilla fija por contraste.
"""
import numpy as np

SEMILLA = 2026
REPLICAS = 10_000
NIVEL = 0.95

SUJETOS = [
    "LocaleUtils.toLocale", "ArrayUtils.insert", "Fraction.getReducedFraction",
    "StringUtils.stripStart", "CharSetUtils.squeeze", "PatternOptionBuilder.parsePattern",
    "DurationFormatUtils.formatDurationWords", "Conversion.intArrayToLong",
    "Base64.isBase64", "ExceptionUtils.removeCommonFrames", "ClassUtils.toClass",
    "InheritanceUtils.distance",
]
A = np.array([0.000, 0.222, 0.583, 0.636, 0.333, 0.625, 0.000, 0.000, 0.000, 0.000, 0.250, 0.667])
B = np.array([0.071, 0.727, 1.000, 0.800, 1.000, 0.625, 1.000, 1.000, 0.818, 0.600, 0.250, 0.667])
C = np.array([0.000, 0.778, 0.667, 0.700, 0.333, 0.625, 1.000, 0.667, 0.818, 0.600, 0.400, 0.833])


def ic_bootstrap(diferencias, rng, replicas=REPLICAS, nivel=NIVEL):
    n = len(diferencias)
    indices = rng.integers(0, n, size=(replicas, n))
    medias = diferencias[indices].mean(axis=1)
    alfa = (1 - nivel) / 2
    return np.percentile(medias, [100 * alfa, 100 * (1 - alfa)])


if __name__ == "__main__":
    for nombre, d in [("B-A", B - A), ("C-A", C - A), ("B-C", B - C)]:
        rng = np.random.default_rng(SEMILLA)  # misma semilla por contraste: resultado independiente del orden
        lo, hi = ic_bootstrap(d, rng)
        print(f"{nombre}: diferencia media = {d.mean():.3f}; IC 95 % = [{lo:.3f}; {hi:.3f}]")