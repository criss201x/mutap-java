# Informe de evidencia: verificación cualitativa del mecanismo MuTAP sobre ChatTester

**Fecha:** 2026-07-25.
**Objetivo del informe:** confirmar, con evidencia real producida por el pipeline construido en F0-F5, que el mecanismo reimplementado reproduce el patrón algorítmico documentado en las fuentes (Dakhel et al. 2024, MuTAP; Yuan et al. 2024, ChatTester) — **no** replicar sus cifras numéricas, objetivo explícitamente descartado desde el plan inicial por ser inalcanzable (modelos distintos, deriva de versión, lenguaje distinto).

**Los tres patrones de verificación** (definidos en [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](../PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §9):
1. El behavior repair corrige valores de aserción divergentes y descarta aserciones inválidas.
2. El bucle detecta mutantes supervivientes del conjunto-señal y los inyecta en el prompt.
3. Las iteraciones sucesivas fortalecen la suite (matan más mutantes ronda a ronda).

**Conclusión adelantada:** los tres patrones quedan confirmados con evidencia real, en dos sujetos de dos proyectos Maven distintos. Además, el proceso de verificación produjo un hallazgo que las fuentes no podían anticipar (un bug de extracción de valores solo visible con salidas de LLM no triviales), corregido y reverificado contra el modelo real — la evidencia más fuerte de que esta metodología de verificación (real, no solo guionizada) cumplió su propósito.

---

## 1. Resumen

| | |
|---|---|
| Modelo | `qwen2.5-coder:14b` (Ollama local, GPU), `temperature=0` — elección justificada en [docs/DECISION_MODELO_LLM.md](DECISION_MODELO_LLM.md) |
| Sujetos | `Strings.isNumber` (Zappos, Apache-2.0) · `MapUtils.toString` (jInstagram, MIT) — dos proyectos Maven independientes |
| Repeticiones | 3 por sujeto (práctica de ambas fuentes), determinismo perfecto en las 6 corridas — ver §5.4 |
| Arnés | construido en F0-F4, reimplementado sobre AST de Java (JavaParser), reutilizando el patrón arquitectónico de ChatTester (compilador+test-runner reales como oráculo) |
| Evidencia | `out/f4-real/{Strings_isNumber,MapUtils_toString}/<timestamp>/{rounds.jsonl, llm_calls.jsonl, signal_set.json, loop_result.json, meta.json}` de cada corrida; fixtures congeladas en `mutap_java/tests/fixtures/` |

---

## 2. Sujetos y montaje

### 2.1 `Strings.isNumber(String s)` — Zappos zappos-json

Método estático, `String → boolean`. Conjunto-señal congelado (F2): **35 mutantes generados**, **4 nonatos** descartados (variantes ROR de `s == null` contra `<`,`<=`,`>`,`>=` — Java no define operadores de orden para tipos referencia), **31 medidos**. De los 7 supervivientes tras el test-semilla de F2, **4 son matables** (m014, m016, m025, m027) y **3 son mutantes equivalentes** (m009, m019, m032), clasificados por razonamiento directo del código antes de cualquier corrida real ([FASE_4_BUCLE.md](../FASE_4_BUCLE.md) §3) — el techo alcanzable es **24/27 ≈ 0.8889**, nunca 100%.

### 2.2 `MapUtils.toString(Map<K,V> map)` — sachin-handiekar jInstagram

Método estático, `Map → String`, de un **proyecto Maven distinto** (verifica portabilidad del arnés). Conjunto-señal: **5 mutantes generados**, **4 nonatos**, **1 medido** (`map == null` → `map != null`) — elegido deliberadamente como sujeto de amplitud, no de segundo bucle: su rol es ejercitar la ruta de reparación de **String** (con `ComparisonFailure`) que `isNumber` (booleano) nunca activa, y probar portabilidad a otro proyecto ([FASE_5_VERIFICACION.md](../FASE_5_VERIFICACION.md) §2, D5.1).

Ambos sujetos usan el mismo arnés sin ningún cambio de código entre uno y otro — solo tres variables de entorno (`MUTAP_SUBJECT/CLASS/METHOD`).

---

## 3. Patrón 1 — Behavior repair corrige valores divergentes y descarta aserciones inválidas

### 3.1 Caso de control determinista (sin LLM), ambos sujetos

Antes de involucrar al modelo, se verificó el mecanismo con casos de control razonados directamente del código ([FASE_3_REPARACION.md](../FASE_3_REPARACION.md) §8, [FASE_5_VERIFICACION.md](../FASE_5_VERIFICACION.md) §3):

| Sujeto | Aserción de control | Predicción | Resultado real |
|---|---|---|---|
| isNumber | `assertTrue(isNumber("123"))` | KEEP | ✅ |
| isNumber | `assertTrue(isNumber("12.3.4"))` (divergente: real es `false`) | FLIP → `assertFalse` | ✅ |
| isNumber | `assertEquals(true, isNumber("12.3.4"))` | REWRITE → `assertEquals(false, ...)` | ✅ |
| isNumber | `assertTrue(isNumber("abc".substring(10)))` (lanza excepción) | DISCARD | ✅ |
| MapUtils | `assertEquals("{}", toString(emptyMap))` | KEEP | ✅ |
| MapUtils | `assertEquals("X", toString(null))` (divergente: real es `""`) | REWRITE → `""` | ✅ (incluye el caso límite de cadena vacía) |
| MapUtils | `assertEquals("anything", toString(mapConNullKeyMal))` (NPE) | DISCARD | ✅ |

En ambos sujetos, el **invariante de oráculo de regresión** se verificó explícitamente: el método reconstruido (tras KEEP+FLIP+REWRITE, sin los DISCARD) **compila y pasa contra el PUT original sin mutar**. `GATE-F3 PASS (10/10)`, `F5-REPAIR-GATE PASS (9/9)`.

### 3.2 Evidencia orgánica con el LLM real — más fuerte que cualquier caso de control

En la ronda 2 de la corrida real de `isNumber`, el modelo escribió por su cuenta:

```java
assertFalse(Strings.isNumber("-"));
```

Esta aserción es **fácticamente incorrecta**: `isNumber("-")` es realmente `true` (un solo guion pasa la primera verificación del código y el bucle vacío cae al `return true` final — verificado por trazado directo del código fuente). El behavior repair la detectó ejecutándola contra el PUT original, y la **volteó automáticamente**:

```java
assertTrue(Strings.isNumber("-"));   // FLIP aplicado, ronda 2 registra {"FLIP": 1, "KEEP": 2}
```

Esto no fue un caso preparado — es el mecanismo corrigiendo un error real y espontáneo del modelo, en las 3 repeticiones de forma idéntica.

### 3.3 El hallazgo más significativo: un bug real de extracción, encontrado por la verificación con LLM real

La primera corrida real de `MapUtils.toString` produjo una aserción reparada con un valor claramente corrupto: `assertEquals("{[ ]one -", ...)`. Investigado a fondo ([FASE_5_VERIFICACION.md](../FASE_5_VERIFICACION.md) §9.9):

- **Causa:** `org.junit.ComparisonFailure` de JUnit **trunca su propio mensaje** con `"..."` cuando expected/actual comparten un prefijo largo — el valor completo nunca llega al texto del error. Además, el extractor de `expected`/`actual` (`surefire.py`, desde F1) usaba un regex perezoso que se cortaba en el **primer** `>` que encontrara, y el formato de `MapUtils.toString` usa flechas `"->"` que contienen un `>` literal — nunca antes puesto a prueba por un valor con su propio delimitador embebido.
- **Gravedad, verificada empíricamente antes de corregir nada:** se inyectó la suite generada contra el `MapUtils.java` **prístino** en un contenedor aislado — **falló**. El `MS=1.0` reportado era válido respecto al mutante, pero la aserción superviviente era falsa independientemente de la mutación: violaba el invariante central del mecanismo.
- **Corrección:** regex codicioso (ancla en el último `>`, no el primero) + una función que detecta la señal de truncamiento de JUnit y, al detectarla, **se niega a adivinar** — devuelve "no extraíble", y la política de reparación (sin cambios) cae a `DISCARD` en vez de insertar un valor falso.
- **Reverificación contra el modelo real:** se repitió la corrida; incidencia de reparación pasó de `{KEEP:2, REWRITE:1}` (con el valor corrupto) a `{KEEP:2, DISCARD:1}` — y se confirmó **empíricamente** que la suite corregida sí pasa contra el PUT prístino. Estable en las 3 repeticiones posteriores al fix.

Este hallazgo es la evidencia más contundente de que la verificación con LLM real (frente al doble guionizado) cumplió su propósito: **ningún caso de control armado a mano en cuatro fases previas** tenía un valor con un delimitador embebido lo bastante largo para disparar la compactación de JUnit. Hacía falta que un modelo real generara un valor de test no trivial para exponerlo.

---

## 4. Patrón 2 — El bucle detecta mutantes supervivientes y los inyecta en el prompt

Verificado estructuralmente (determinista, independiente del LLM: el orden de selección de supervivientes lo fija `signal_set.json` congelado) y confirmado en las corridas reales:

- El `prompt.txt` persistido de cada ronda de augmentación contiene, literalmente, el `mutated_method_src` del mutante seleccionado en la sección `# Instruction`. Ejemplo, ronda 2 de `isNumber` (mutante `m014`, `s.charAt(0) < '-'`): el fragmento mutado del método aparece verbatim en el prompt que se le envió al modelo — verificado con `grep` directo sobre el archivo persistido.
- Ningún mutante se usa dos veces como semilla en ninguna corrida (7 supervivientes de F2 → 6 rondas de augmentación reales tras el propio test inicial del modelo, cada una con un mutante distinto; 1 mutante de MapUtils → 0 rondas de augmentación, correctamente, porque el propio test inicial ya lo mató — bucle fino, no fallo, ver §6).
- `llm_calls.jsonl` registra cada llamada con el prompt completo, la respuesta completa y el tiempo — trazabilidad total de qué se le mostró al modelo en cada ronda y qué respondió.

---

## 5. Patrón 3 — Las iteraciones fortalecen la suite (MS no decreciente, con incrementos)

### 5.1 Trayectoria real de `isNumber` (idéntica en las 3 repeticiones)

| Ronda | Mutante mostrado | Nuevos muertos | MS acumulado |
|---|---|---|---|
| 0 (test inicial, 10 aserciones del propio modelo) | — | 18 mutantes | **0.7500** (18/24) |
| 1 | `m009` (equivalente) | `m002, m007, m010` | **0.7778** (21/27) |
| 2 | `m014` | `m025` | **0.8148** (22/27) |
| 3 | `m019` (equivalente) | — | 0.8148 |
| 4 | `m027` | — | 0.8148 |
| 5 | `m032` (equivalente) | — | 0.8148 |
| **Final** | — | — | **0.8148** (22/27), parada `NO_UNUSED_SURVIVORS` |

**MS no decreciente con incrementos estrictos** (0.75→0.7778→0.8148): confirmado. **`killed(i) ⊇ killed(i-1)` en las 6 rondas**: confirmado — la re-medición incremental (F4 §5.3) coincidió exactamente con la re-medición completa final en las 3 corridas, validando empíricamente el argumento de monotonía (los AUTs se añaden como `@Test` separados, nunca revive un mutante ya muerto).

**Dos instancias reales del fenómeno "un test mata mutantes distintos al que se le mostró"** (descrito en la Fig. 3 del paper de MuTAP): la ronda 1 (semilla = `m009`, un mutante equivalente e inmatable) produjo un test que, sin poder matar a `m009` por definición, sí convirtió tres mutantes previamente `PROBLEMATIC` en `KILLED` (`m002, m007, m010`); la ronda 2 (semilla = `m014`) produjo un test que no mató a `m014` pero sí mató a `m025`, un mutante ROR vecino en una comparación distinta.

### 5.2 Dónde el modelo tuvo éxito y dónde no, con el razonamiento exacto

De los 4 mutantes matables predichos por razonamiento manual antes de cualquier corrida ([FASE_4_BUCLE.md](../FASE_4_BUCLE.md) §3):

| Mutante | Resultado | Análisis |
|---|---|---|
| **m016** (`charAt(0) > '-'`) | ✅ Matado, ronda 0 | El propio test inicial del modelo incluye `assertFalse(isNumber(" "))` — un testigo *distinto* al `"+123"` razonado a mano, pero de la **misma clase de equivalencia** (primer carácter no-dígito con valor ASCII menor que `'-'`). El modelo encontró el input asesino **sin que se le mostrara el mutante** |
| **m025** (`c <= '.'`) | ✅ Matado, ronda 2 (efecto colateral) | No por el test escrito *para* m025 — lo mató el test escrito para `m014` |
| **m014** (`charAt(0) < '-'`) | ❌ Sobrevive, aun mostrado explícitamente | El modelo escribió `assertFalse(isNumber("-")); assertFalse(isNumber("--123")); assertFalse(isNumber("123-"))` — identificó correctamente la **zona** de código (manejo de `'-'`), pero exploró variantes de guiones múltiples/mal colocados, nunca un primer-carácter no-dígito **distinto** de `'-'` con ASCII menor a 45, que es lo único que expone la comparación ordinal mutada |
| **m027** (`c >= '.'`) | ❌ Sobrevive, aun mostrado explícitamente | El modelo escribió `assertTrue(isNumber("123.")); assertFalse(isNumber("123.45.67"))`, con el comentario `// This should fail on the mutated version` — creía haber apuntado al mutante, pero ambos inputs usan solo dígitos y `'.'` literal; ninguno usa una **letra** dentro de la cadena, que es lo único que expone que `>=` acepta de más frente a `==` |

**Lectura honesta:** en los dos casos de fallo, el modelo razona correctamente *qué zona del código cambió*, pero no siempre completa el paso de **comparación ordinal de caracteres (ASCII)** necesario para construir el input discriminante. Esto es información sobre la **capacidad del modelo** en esta tarea específica, no un fallo del **mecanismo** — que hizo exactamente lo que debía: inyectar el mutante correcto, en el prompt correcto, en el momento correcto.

### 5.3 `MapUtils.toString` — bucle fino, resultado correcto por la razón correcta

Con un solo mutante en el conjunto-señal, el test inicial del modelo (que incluye un caso de mapa vacío, correcto y suficiente) lo mata en la ronda 0 → `MS=1.0`, cero rondas de augmentación. No es una demostración pobre del patrón 3 — es la consecuencia esperada de un método con superficie de mutación mínima, predicha en el plan antes de correr nada ([FASE_5_VERIFICACION.md](../FASE_5_VERIFICACION.md) §2).

### 5.4 Determinismo entre repeticiones

Las 3 repeticiones de cada sujeto (`temperature=0`) dieron resultados **idénticos byte a byte**: mismo MS, misma trayectoria de rondas, mismo `final_suite.java`, y en `MapUtils` el mismo detalle exacto de reparación (`KEEP`/`DISCARD`) las 3 veces. El "rango entre repeticiones" que el protocolo preveía reportar resultó degenerado (rango de un solo punto) — un hallazgo válido en sí mismo sobre el comportamiento de este modelo local a `temperature=0`, no una laguna de la evidencia.

---

## 6. Amplitud y portabilidad

El arnés completo (F0-F4) corrió sin ningún cambio de código sobre un segundo proyecto Maven (jInstagram, licencia MIT, distinto de Zappos), cambiando solo tres variables de entorno. Esto demuestra que el diseño no está sobreajustado al primer sujeto — incluyendo la generalización del compile-repair (D4.4) y la robustez de solidez desacoplada de potencia (§4 de [FASE_4_BUCLE.md](../FASE_4_BUCLE.md): un AUT que no compila se descarta, nunca produce un kill erróneo).

El segundo sujeto también ejercitó una ruta del mecanismo que el primero no cubría: la reparación de aserciones **String** vía `ComparisonFailure` (frente al `FLIP` booleano de `isNumber`) — y fue precisamente esa ruta la que expuso el bug de extracción documentado en §3.3.

---

## 7. Desviaciones y límites, contrastados contra la fuente

| Límite | Detalle | Contraste con la fuente |
|---|---|---|
| MS=100% inalcanzable en `isNumber` | 3 mutantes equivalentes (m009, m019, m032) | El propio paper de MuTAP reconoce que la minimización/augmentación no siempre alcanza 100%; el Alg. 5 (línea 8) contempla explícitamente la parada por agotamiento de supervivientes, no solo por MS=100% |
| ~43% de los supervivientes usados no aportan MS (3 de 7 en isNumber) | m009, m019, m032 nunca killeados pese a ser semilla de una ronda | Consistente con el hallazgo del paper de MuTAP: hasta ~27% de los mutantes usados para aumentar el prompt no mejoran el MS |
| Behavior repair v1 limitado a aserciones "primitivas" | REWRITE requiere que JUnit no compacte/trunque el mensaje (D3.4) | El propio paper de MuTAP (§5.4) reconoce que su Intended Behavior Repair "solo maneja aserciones primitivas" — nuestro límite es más preciso (documentado con el mecanismo exacto de JUnit que lo causa) pero de la misma naturaleza |
| Compile-repair v1 acotado (retry con el error), sin el Code Analyzer completo de ChatTester | Suficiente para ambos sujetos (estáticos, sobre tipos JDK); robustez argumentada en D4.4 | Degradación grácil documentada: un sujeto que sí necesitara el Code Analyzer completo lo mostraría como errores de compilación persistidos, no como fallo silencioso |
| Código muerto tras un DISCARD con prefijo (statements de setup que quedan sin usar) | Observado en `MapUtils` (F3 control case y en la corrida real corregida) | Inofensivo (no viola el invariante de regresión); arreglarlo requeriría análisis de vida de variables, fuera del alcance de v1 |
| Determinismo perfecto en las repeticiones, no un "rango" | `temperature=0` sobre un modelo local | Consistente con la práctica documentada de ambas fuentes de fijar `temperature=0` para reproducibilidad |

---

## 8. Conclusión

Los tres patrones de verificación quedan confirmados con evidencia real, reproducible, sobre dos sujetos de proyectos independientes:

1. **Behavior repair** corrige valores divergentes (`FLIP`, `REWRITE`) y descarta aserciones inválidas (`DISCARD`), verificado tanto en casos de control deterministas como — de forma más convincente — en un error genuino y espontáneo del modelo real que el mecanismo corrigió sin intervención.
2. **Inyección de mutantes supervivientes**: cada ronda de augmentación contiene, verbatim, el fragmento de código mutado en el prompt enviado al modelo, y cada mutante se usa como semilla como máximo una vez.
3. **Fortalecimiento por rondas**: el MS crece de forma monótona con incrementos estrictos, y el conjunto de mutantes muertos solo puede crecer (verificado empíricamente, no solo argumentado).

El proceso de verificación, además, cumplió una función que ningún caso de control guionizado podía cumplir: **encontrar un bug real** en la extracción de valores de JUnit, invisible en cuatro fases de pruebas deterministas, y solo expuesto por un LLM real generando una salida no trivial — corregido, y la corrección reverificada contra el mismo modelo real que expuso el problema. Es la demostración más directa de que la reimplementación no solo *parece* funcionar, sino que **se comportó como el mecanismo que las fuentes describen** cuando se puso a prueba en las condiciones reales para las que fue diseñado.

---

*Informe redactado a partir de la evidencia real producida por 6 corridas (`out/f4-real/`: 3× `isNumber`, 3× `MapUtils.toString`, con el fix de extracción activo en las 3 de MapUtils) más los casos de control deterministas de F3/F5, todo con `qwen2.5-coder:14b` vía Ollama local, `temperature=0`. Ver [FASE_4_BUCLE.md](../FASE_4_BUCLE.md) y [FASE_5_VERIFICACION.md](../FASE_5_VERIFICACION.md) para el detalle de implementación y ejecución que sustenta cada afirmación de este informe.*
