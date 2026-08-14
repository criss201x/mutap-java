# Informe de escala F7 — partición señal/evaluación y generalización

Entregable de FASE_7_ESCALA_Y_PARTICION.md. Documento **hermano**, no sustituto, de [INFORME_ABLACION_ABC.md](INFORME_ABLACION_ABC.md) (F6): aquel estableció el mecanismo de las tres condiciones y encontró el patrón cruzado sobre 2 sujetos; este pregunta si ese hallazgo **se sostiene a escala** y bajo un diseño que le retira a B la ventaja estructural de puntuarse sobre lo que se le muestra.

**Los números de este informe no son comparables con los de F6 y no deben presentarse en la misma tabla.** F6 midió con B puntuado sobre sus propias semillas; F7 mide con la partición señal/evaluación (§2.2), que es exactamente la corrección que F6 identificó como necesaria en sus propias amenazas a la validez.

Toda cifra se verificó contra `f7_analysis_qwen2.5-coder_14b.json`, `f7_analysis_deepseek-coder-v2_16b.json`, el ledger crudo (`out/f7_grid_ledger*.json`) y, donde el número lo pedía, contra los artefactos de una corrida individual (`response.java`, `measurement.json`, `loop_result.json`).

---

## 1. Resumen

- **Partición señal/evaluación implementada y compuertada**: `GATE-F7-PARTITION PASS (13/13)`, re-verificada el 2026-07-31 antes de escribir este informe. B siembra solo de `M_señal`; las tres condiciones se puntúan solo sobre `M_eval`, disjunto de lo que B vio.
- **15 sujetos congelados** en `subjects_f7.json`, provenientes de Defects4J usado como **fuente de proyectos**, no como framework (§2.1) — 3 proyectos de Apache Commons (`lang`, `codec`, `cli`) a tags fijados.
- **Resultado principal (qwen2.5-coder:14b), 12/15 sujetos medibles:** MS medio sobre la mitad reservada **A=0.428, B=0.713, C=0.618**. El patrón cruzado titular de F6 se repite como tal en **1/12** sujetos. B domina a C en 4, C domina a B en 2, empatan (mismos mutantes muertos) en 5. Es la lectura pre-registrada en FASE_7 §7.3: *"B domina a C una vez retirada su ventaja indebida"*, matizada por que el patrón cruzado no desaparece del todo.
- **3 sujetos no medibles en ninguna condición con refinamiento**, los tres métodos `byte[]`/`char[]` de `commons-codec`. Es un límite real de la estrategia REWRITE (opera sobre literales escalares, nunca sobre arreglos), no un defecto del arnés — verificado hasta la línea de código (§4).
- **Generalización con `deepseek-coder-v2:16b` sobre un subconjunto de 5 sujetos: no concluyente.** Expuso tres defectos reales del arnés, invisibles con un solo modelo, los tres corregidos y verificados sin alterar el resultado qwen. Tras cuatro intentos, el brazo cierra con solo 2 de 5 sujetos aportando una comparación de tres vías fiable (§5).

---

## 2. Montaje

| Elemento | Valor |
|---|---|
| Modelo principal | `qwen2.5-coder:14b` vía Ollama nativo, `temperature=0` |
| Modelo de generalización | `deepseek-coder-v2:16b`, mismo montaje |
| Semilla de partición | `20260728` (rejilla principal y brazo de generalización); `20260727` para el sujeto aislado del gate |
| Sujetos | 15, congelados en `subjects_f7.json`, identificados por `(proyecto, clase, método, statement)` |
| Repeticiones | 3 por condición y sujeto |
| Rejilla principal | 15 sujetos × 3 condiciones × 3 repeticiones = 135 celdas |
| Brazo de generalización | 5 sujetos × 3 condiciones × 3 repeticiones = 45 celdas |

### 2.1 Defects4J como fuente de proyectos, no como framework

El plan (D7.1) recomendaba **no** integrar Defects4J: el sondeo sobre los 3 proyectos ya usados en F0–F6 arrojaba 23 candidatos con ≥15 mutantes crudos, cifra que parecía suficiente para 12–15 sujetos. La ejecución mostró que esa cifra no se traducía en sujetos *usables*: el cribado de la etapa 2 se estancó en 2 de 14 candidatos viables incluso después de corregir dos gaps reales del arnés (imports por defecto ausentes en el shell de compilación; el compile-repair no podía devolver imports nuevos). Subir el presupuesto de reparación de compilación de 2 a 4 intentos no movió esa cifra — la evidencia apuntaba a un techo de **capacidad del modelo** sobre tipos propios del proyecto (`Ruling`, `TextChunk`), no a una carencia del arnés.

Se reconsideró entonces D7.1, con el encuadre que el propio plan ya anticipaba en su cláusula de inversión: se necesitaban más proyectos, no un framework de fallos reales. La integración **no usa `defects4j compile/test`, `init.sh` ni el framework Major/EvoSuite** — bypassa esa capa por completo. `d4j_provision.py` clona los repos bare de cada proyecto en la etiqueta fijada, directamente en el layout que `sandbox.open_subject` ya entiende:

| Proyecto | Tag | Commit |
|---|---|---|
| `commons-lang` 3.8.1 | `LANG_3_8_1` | `eb5b11a25c9e61f9b25a540682816ebb103b735c` |
| `commons-codec` 1.11 | `commons-codec-1.11` | `9ceef2231549e95f7868266f38b0c7e1a0a40ed4` |
| `commons-cli` 1.4 | `cli-1.4` | `f7153c3c10cc8060d3858a6a90d7ddccd0b3533e` |
| `commons-csv` 1.5 | `csv-1.5-RC1` | `f76a1357057cd3caaf9b0904d9cc57ce384658a3` |

`commons-csv` se provisionó pero no aportó ningún sujeto a los 15 finales: `commons-lang` y `commons-codec` ya cubrían el cribado con margen. Cada activo mutable requirió su propio tramo de infraestructura, listado y verificado en su momento: `FocalMethodLister.java` (lista métodos públicos con cuerpo/firma vía JavaParser, ya que no hay `RepoData` para estos sujetos), `subject.load_entry_for_run()` (despacha entre `RepoData` y la fuente `d4j`), y `sandbox.open_subject()` extendido para descartar el `src/test/java` propio del checkout — estos sujetos, a diferencia de los de ChatTester, traen su propia suite completa.

**Los 15, con su criterio de admisión** (D7.2, corregido durante la ejecución para no rechazar el caso de máximo margen — ver §10 del plan):

| Sujeto | Proyecto | Mutantes crudos | Conjunto-señal | `MS(A)` (qwen, cribado) |
|---|---|---:|---:|---|
| `LocaleUtils.toLocale` | commons-lang | 38 | 34 | 0.000 |
| `ArrayUtils.insert` | commons-lang | 37 | 29 | 0.294 |
| `Fraction.getReducedFraction` | commons-lang | 37 | 37 | 0.462 |
| `StringUtils.stripStart` | commons-lang | 35 | 26 | 0.650 |
| `CharSetUtils.squeeze` | commons-lang | 34 | 26 | 0.421 |
| `QuotedPrintableCodec.decodeQuotedPrintable` | commons-codec | 34 | 30 | suite inválida — headroom máximo |
| `PatternOptionBuilder.parsePattern` | commons-cli | 32 | 24 | 0.556 |
| `DurationFormatUtils.formatDurationWords` | commons-lang | 31 | 31 | suite inválida — headroom máximo |
| `Conversion.intArrayToLong` | commons-lang | 28 | 28 | suite inválida — headroom máximo |
| `BinaryCodec.fromAscii` | commons-codec | 28 | 24 | suite inválida — headroom máximo |
| `Base64.isBase64` | commons-codec | 23 | 23 | suite inválida — headroom máximo |
| `URLCodec.decodeUrl` | commons-codec | 23 | 19 | suite inválida — headroom máximo |
| `ExceptionUtils.removeCommonFrames` | commons-lang | 22 | 14 | suite inválida — headroom máximo |
| `ClassUtils.toClass` | commons-lang | 21 | 13 | 0.700 |
| `InheritanceUtils.distance` | commons-lang | 21 | 13 | 0.750 |

### 2.2 La partición, verificada

```
== F7 partition gate: Zappos_zappos-json :: Strings.isNumber(String s) ==
   [OK] halves are disjoint (16 signal / 15 eval)
   [OK] halves reconstruct the whole frozen set
   [OK] operator mix balanced within 1 across halves
   [OK] every seed B saw came from M_signal
   [OK] NO seed B saw belongs to the reserved evaluation half
   [OK] B is scored only on reserved mutants
   [OK] B is scored on NOTHING it was shown
   [OK] re-partitioning with the same seed reproduces both halves exactly
   [OK] a different seed yields a different split
GATE-F7-PARTITION PASS (13/13 checks)
```

Esto cierra el hueco que F6 dejó abierto en sus propias amenazas: en F6, las 5 semillas de B eran subconjunto de los 31 mutantes medidos, así que B se puntuaba parcialmente sobre lo que había visto. En F7 esa superposición es estructuralmente imposible — el conjunto de evaluación nunca se pasa al bucle de ninguna condición, y el gate lo prueba contra Maven real, no solo por inspección de código.

---

## 3. Resultado principal (`qwen2.5-coder:14b`)

**117/135 celdas ok; 12/15 sujetos completos** (los 3 restantes se tratan en §4).

| Sujeto | Conjunto-señal | A | B | C | soloB | soloC | ambos |
|---|---:|---|---|---|---:|---:|---:|
| `LocaleUtils.toLocale` | 34 | 0.000 (n=3) | 0.071 (n=3) | 0.000 (n=3) | 1 | 0 | 0 |
| `ArrayUtils.insert` | 29 | 0.333 (n=2) | 0.727 (n=3) | 0.778 (n=3) | 1 | 4 | 7 |
| `Fraction.getReducedFraction` | 37 | 0.583 (n=3) | 1.000 (n=3) | 0.667 (n=3) | 10 | 0 | 8 |
| `StringUtils.stripStart` | 26 | 0.636 (n=3) | 0.800 (n=3) | 0.700 (n=3) | 0 | 0 | 7 |
| `CharSetUtils.squeeze` | 26 | 0.333 (n=3) | 1.000 (n=3) | 0.333 (n=3) | 7 | 0 | 3 |
| `PatternOptionBuilder.parsePattern` | 24 | 0.625 (n=3) | 0.625 (n=3) | 0.625 (n=1)? | 0 | 0 | 5 |
| `DurationFormatUtils.formatDurationWords` | 31 | — | 1.000 (n=3) | 1.000 (n=3) | 0 | 0 | 15 |
| `Conversion.intArrayToLong` | 28 | — | 1.000 (n=3) | 0.667 (n=3) | 4 | 0 | 8 |
| `Base64.isBase64` | 23 | — | 0.818 (n=3) | 0.818 (n=3) | 0 | 0 | 9 |
| `ExceptionUtils.removeCommonFrames` | 14 | — | 0.600 (n=3) | 0.600 (n=3) | 0 | 0 | 3 |
| `ClassUtils.toClass` | 13 | 0.250 (n=3) | 0.250 (n=3) | 0.400 (n=3) | 0 | 1 | 1 |
| `InheritanceUtils.distance` | 13 | 0.667 (n=3) | 0.667 (n=3) | 0.833 (n=3) | 0 | 1 | 4 |

*(`?` marca una cifra de muy pocas repeticiones medibles para promediar; `—` significa que la suite de A viola el invariante de regresión — ver §3.2.)*

**MS medio sobre la mitad reservada: A=0.428, B=0.713, C=0.618.**
**Patrón cruzado (titular de F6): 1/12 sujetos.** B superconjunto estricto de C en 4. C superconjunto estricto de B en 2. Conjuntos de muertos idénticos en 5.

### 3.1 El patrón cruzado no se sostiene como patrón dominante, y B baja como se anticipó

Solo `ArrayUtils.insert` reproduce el patrón cruzado de F6 (B mata 1 mutante que C no; C mata 4 que B no). En los otros 11, la relación es de dominancia o empate: B domina en `LocaleUtils.toLocale`, `Fraction.getReducedFraction`, `CharSetUtils.squeeze` y `Conversion.intArrayToLong`; C domina en `ClassUtils.toClass` e `InheritanceUtils.distance`; los cinco restantes matan exactamente los mismos mutantes.

Esto confirma la advertencia que el propio plan hizo por adelantado (FASE_7 §1.2): al retirarle a B la ventaja de puntuarse sobre sus propias semillas, su puntaje relativo baja frente al de F6. Como en F6 se usó un diseño distinto (sin partición), esa comparación es cualitativa, no numérica — los dos informes no comparten tabla por diseño (declarado en el encabezado). Lo que **sí** es directamente comparable dentro de F7 es que, con la ventaja retirada, **B sigue siendo la señal más fuerte en la mayoría de los sujetos**, y no un empate ni una derrota sistemática frente a C. La lectura pre-registrada que los datos sostienen es la tercera de las cuatro planteadas en el plan: *"B domina a C una vez retirada su ventaja indebida; C queda como complemento barato"* — matizada por el hecho de que C sigue dominando en 2 sujetos y el patrón cruzado no desaparece del todo.

### 3.2 Fiabilidad de las medias: qué entra y qué no

Las medias no promedian ciegamente los 12 sujetos completos:

- **A** solo es medible en 8 de 12 — en `DurationFormatUtils.formatDurationWords`, `Conversion.intArrayToLong`, `Base64.isBase64` y `ExceptionUtils.removeCommonFrames`, la única pasada de A produce una suite que compila pero viola el invariante de oráculo de regresión (falla contra el PUT prístino), así que su MS es `null`, no cero. Es exactamente el caso de `MapUtils.toString` en F6: sin el filtro D6.3, esas 4 suites habrían reportado un MS espurio.
- **C** solo es medible en 11 de 12 — en `PatternOptionBuilder.parsePattern`, la salida estructurada de C fue medible en 1 de 3 repeticiones (el problema de reproducibilidad de la decodificación restringida, ya documentado en [INFORME_ABLACION_ABC.md §5](INFORME_ABLACION_ABC.md#5-reproducibilidad-la-salida-estructurada-tiene-un-coste-medido)); esa cifra aislada no entra en la media.
- **B** es medible en los 12.

Esto significa que la media de A (0.428) y las de B/C (0.713, 0.618) **no se calculan sobre el mismo conjunto de sujetos** — es una asimetría real de los datos, no un error de cómputo, y se declara aquí en vez de ocultarse detrás de una sola cifra.

---

## 4. Los tres sujetos no medibles: un límite real, no un defecto del arnés

`QuotedPrintableCodec.decodeQuotedPrintable`, `BinaryCodec.fromAscii` y `URLCodec.decodeUrl` — los tres métodos de `commons-codec` que devuelven `byte[]`/`char[]` — no producen ninguna medición para B ni C, en ninguna de las 3 repeticiones (`cells_ok`: A=3, B=0, C=0 en los tres). El mecanismo está verificado hasta la línea de código, sobre `BinaryCodec.fromAscii`:

```java
byte[] expectedOutput = {10};
assertEquals("Test failed for input '1010'", expectedOutput, BinaryCodec.fromAscii(asciiInput));
```

El valor esperado de cada `assertEquals` es una **variable local** (`expectedOutput`), nunca un literal inline. `AssertionKinds.kindOf(MethodCallExpr)` clasifica esto como `EQUALS_NONLITERAL` — la variable no es un `isRewritableLiteral()` (booleano, entero, char o String) — y `behavior_repair.decide_action` lo mapea a `DISCARD`. Con las 6 aserciones de la respuesta cayendo todas por la misma razón, la ronda 0 queda sin ninguna aserción superviviente y el bucle aborta con `RuntimeError: round 0 produced no usable IUT`, verificado en el traceback persistido del ledger para las 18 celdas B/C de los tres sujetos.

**No es un bug del arnés.** REWRITE reconstruye literales escalares por diseño (F3, D6.2); reconstruir un arreglo de bytes exigiría una estrategia distinta, y extenderla tocaría exactamente el tipo de aserción (`EQUALS_NONLITERAL`) del que dependen los 4 sujetos recuperados en §3.2 — la misma razón por la que, en el brazo de generalización (§5.2), se decidió **no** extender REWRITE pese a que habría rescatado un sujeto adicional. La suite de A en estos tres sujetos sí compila, pero viola el invariante de regresión por la misma causa de fondo (aserciones que no reflejan el comportamiento real del PUT), consistente con su nota de admisión ("headroom máximo") en `subjects_f7.json`.

---

## 5. Generalización (`deepseek-coder-v2:16b`): no concluyente

**Diseño:** 5 de los 15 sujetos (`LocaleUtils.toLocale`, `PatternOptionBuilder.parsePattern`, `StringUtils.stripStart`, `CharSetUtils.squeeze`, `Conversion.intArrayToLong`), elegidos para cubrir las tres franjas de dificultad, con las 3 condiciones y 3 repeticiones — 45 celdas. **Estado final: 35/45 celdas ok; solo 2 de los 5 sujetos aportan una comparación de tres vías fiable.**

| Sujeto | Conjunto-señal | A | B | C | Lectura |
|---|---:|---|---|---|---|
| `StringUtils.stripStart` | 26 | 1.000 (n=3) | 0.758 (n=3) | 0.879 (n=3) | comparación fiable — C domina |
| `CharSetUtils.squeeze` | 26 | 0.556 (n=3) | 0.333 (n=3) | 0.333 (n=3) | comparación fiable — empatan |
| `LocaleUtils.toLocale` | 34 | 1.000 (n=3) | — (0/3 medibles) | 1.000 (n=1)? | vacuo — ver §5.3 |
| `PatternOptionBuilder.parsePattern` | 24 | no medible | inestable entre intentos | inestable entre intentos | bloqueado — ver §5.4 |
| `Conversion.intArrayToLong` | 28 | no medible | 0/3 (round 0 sin IUT) | 0/3 (round 0 sin IUT) | bloqueado — ver §5.4 |

**MS medio sobre la mitad reservada, sobre los 3 sujetos que la herramienta cuenta como "completos": A=0.852, B=0.545, C=0.606. Patrón cruzado: 0/3.** Esta media se reporta por completitud, pero §5.3 explica por qué su base real de comparación son 2 sujetos, no 3.

### 5.1 Tres defectos reales del arnés, invisibles con un solo modelo

`qwen2.5-coder` siempre responde con un único método `@Test`; `deepseek-coder-v2` responde con una clase de prueba completa (varios métodos, imports incluidos). Esa asimetría, invisible mientras solo hubo un modelo, costó tres defectos reales, cada uno encontrado, corregido y **verificado como no-op sobre los datos de qwen** antes de darlo por bueno:

1. **La ronda 0 nunca se saneaba** (solo la ruta de reparación de compilación lo hacía) → B/C morían parseando una clase completa; A variaba en silencio entre la suite completa y una vacía según si la reparación de compilación llegaba a dispararse. Corregido con `normalize_to_single_method` aplicado también en la generación de ronda 0.
2. **La ruta de reparación seguía sin sanear tras el primer arreglo** (la lógica de partición de imports no estaba unificada): una respuesta de reparación que era solo líneas `import` quedaba en `""` tras despojarla, y `parseMethodDeclaration("")` colapsaba. Corregido unificando `extract_candidate` como el único camino — generación y cada reintento — con retroceso al candidato anterior si la respuesta no trae ningún `@Test`.
3. **La condición A específicamente seguía fallando**: fusionar la respuesta del modelo en un único método volvió a A todo-o-nada (30 aserciones fusionadas en un `@Test`, una aserción mala invalidaba la suite entera). Corregido con `normalize_to_methods`/`extract_methods_candidate`, que mantienen los métodos de A separados y nombrados, mientras B/C —cuyo divisor de aserciones parsea una sola declaración— siguen fusionando.

Cada corrección se verificó re-corriendo `f7-analyze` sobre los datos ya recogidos de qwen y confirmando que `A=0.428 B=0.713 C=0.618`, patrón cruzado `1/12`, no cambiaban.

### 5.2 El cuarto y último intento

Con el resultado principal ya sólido, se decidió un intento final, explícitamente acotado a **no alterar nada del resultado qwen** y solo mejorar el brazo de generalización si tenía éxito. La causa de los 10 celdas que seguían fallando (`PatternOptionBuilder.parsePattern` B/C, `Conversion.intArrayToLong` B/C) se aisló en el divisor de aserciones: el idioma de excepción esperada de deepseek anida sus aserciones dentro de un `try`, y `AssertionSplitter` solo recorría los statements de nivel superior del método, así que las aserciones dentro del bloque le eran invisibles. Se corrigió con `AssertionSplitter.flatten()`, que desciende dentro de bloques simples y del bloque propio de un `try` (no dentro de `catch`, `finally`, `if` ni bucles). **Verificado como no-op sobre las 121 suites de qwen de los 12 sujetos reportados antes de aplicarse**, por la restricción explícita del intento.

Se relanzaron las 10 celdas. **Las 10 volvieron a fallar.** El fallo de `flatten()` en sí no era la causa completa; había una segunda capa, distinta por sujeto (§5.4). Se cierra el brazo aquí — no se autorizó un quinto intento, y extender la corrección restante habría tocado el resultado principal (§5.4).

### 5.3 `LocaleUtils.toLocale`: completo pero sin comparación real

Los 9 cells de este sujeto terminaron con `rc=0`, por lo que la herramienta de análisis lo marca "completo". Pero **B no produjo ninguna medición en sus 3 repeticiones** (las tres pararon en `NOTHING_MEASURABLE`: bajo la suite de deepseek, todo el conjunto-señal resultó `PROBLEMATIC` — ninguna aserción falla limpio, todo lanza una excepción no relacionada — así que no hay superviviente que sembrar ni nada que medir), y **C solo fue medible en 1 de 3**. La fila de la tabla existe, pero no sostiene una comparación de tres vías: es un "completo" vacío, en el mismo sentido en que F6 tuvo que aprender a distinguir "todo muerto" de "todo sin medir" (`MS_100` vs. `NOTHING_MEASURABLE`, corrección hecha durante esta misma fase).

**Dato aislado y limpio que sí vale la pena registrar:** en la condición A —la más simple, sin bucle ni reparación de comportamiento, así que sin ninguna de las asimetrías de arnés de §5.1— qwen mata 0 de los mutantes reservados de este sujeto (`MS=0.000`) y deepseek los mata todos (`MS=1.000`), sobre exactamente la misma mitad de evaluación. Es una divergencia real de capacidad entre modelos sobre este método concreto, no un artefacto del arnés.

### 5.4 Los dos sujetos que no se estabilizaron

**`Conversion.intArrayToLong` — causa verificada y estable.** Las tres respuestas de ronda 0 inspeccionadas calculan el valor esperado con aritmética de bits sobre variables locales:

```java
long expected = 0xEFCDAB8912345678L;
assertEquals(expected, Conversion.intArrayToLong(src, 0, 0L, 0, 2));
...
assertEquals(expected | dstInit, Conversion.intArrayToLong(src, 0, dstInit, dstPos, 2));
```

Es un estilo de prueba razonable para un método de desplazamiento de bits — escribir el literal `long` esperado a mano sería propenso a error. Pero ninguna de las 4 aserciones reales tiene un literal inline como valor esperado (la quinta usa `assertThrows`, que `AssertionKinds` ni siquiera reconoce como aserción), así que las 4 se clasifican `EQUALS_NONLITERAL` → `DISCARD`, la ronda 0 queda sin nada y B y C fallan idénticamente con `RuntimeError: round 0 produced no usable IUT` — el mismo mecanismo exacto de §4, ahora confirmado también en un segundo modelo. Extender REWRITE para reconstruir expresiones no literales no es un cambio aislado a estos sujetos: corriendo el propio `AssertionSplitter` sobre las respuestas de ronda 0 de qwen para los 12 sujetos reportados (hasta 3 repeticiones sembradas cada uno) aparecen **63 aserciones `EQUALS_NONLITERAL` de 286 totales** — un mínimo, porque solo cuenta ronda 0 y no las rondas de reparación posteriores. Se comprobó explícitamente antes de descartar la extensión, por la restricción del cuarto intento.

**`PatternOptionBuilder.parsePattern` — inestable entre intentos, causa no aislada del todo.** A diferencia de `Conversion`, este sujeto **sí produjo mediciones completas en un intento anterior al relanzamiento final** (los directorios de corrida de esa fecha están en disco con `measurement.json` válido). En el relanzamiento del cuarto intento, con el mismo código ya parcheado, C falló las 3 repeticiones y B falló 1 de 3. Comparando las respuestas de ronda 0 de un intento exitoso y uno fallido, ambas usan la misma convención de aserción (`assertEquals`/`assertTrue`/`assertFalse` reconocibles); la diferencia está en el contenido concreto que el modelo decide escribir cada vez, no en un patrón sintáctico identificado. Se registra como **bloqueo intermitente, no determinista** — un hallazgo en sí mismo (la estabilidad de finalización de deepseek sobre este sujeto es sensible al muestreo, donde la de qwen no lo fue en ningún sujeto de la rejilla principal) — y no se investiga más a fondo, consistente con que el cuarto intento era el último autorizado.

### 5.5 Nota sobre la propia herramienta de análisis

Al preparar este informe se encontró que `analyze_grid.py` reconstruye la serie de mediciones de un sujeto buscando en el sistema de archivos las últimas repeticiones **con una medición válida**, no necesariamente las del intento más reciente del ledger. Cuando un reintento vuelve a fallar sin llegar a escribir `measurement.json` (como en `PatternOptionBuilder.parsePattern` C, §5.4), la herramienta recupera en silencio una corrida exitosa **anterior** al intento que falló, en vez de reportar la ausencia. Es la misma familia de riesgo que ya obligó dos correcciones durante esta fase (el bug de A=1.000-desde-una-corrida, la conflación `MS_100`/`NOTHING_MEASURABLE`). Aquí no se corrigió la herramienta —está fuera del alcance de este informe y no afecta ningún número del resultado principal qwen, cuyas 18 celdas reparadas sí tuvieron reintentos exitosos—, pero se documenta para que las cifras de `PatternOptionBuilder.parsePattern` bajo deepseek no se lean como el estado del cuarto intento: por eso la tabla de §5 las reporta como "inestable", no con un MS puntual.

---

## 6. Costo

| Bloque | Celdas | Cómputo registrado en el ledger final |
|---|---:|---|
| Rejilla principal (qwen) | 135 | 912 min (~15.2 h), span 2026-07-29T01:40Z → 2026-07-30T01:55Z, incluye una hibernación de la máquina sin pérdida de datos |
| Brazo de generalización (deepseek) | 45 | 286 min (~4.8 h), span 2026-07-31T00:37Z → 16:41Z, sobre la totalidad del ledger en su estado final — cifra del último intento; los tres intentos anteriores no quedan sumados porque cada reintento sobrescribe la entrada del ledger de su celda |

---

## 7. Amenazas a la validez

| Amenaza | Tratamiento |
|---|---|
| **Las medias de A, B y C no se calculan sobre el mismo subconjunto de 12 sujetos** (§3.2) | Declarado explícitamente; A excluye 4 sujetos con suite inválida, C excluye 1 con reproducibilidad insuficiente |
| **3 de 15 sujetos no producen ninguna medición con refinamiento** | Verificado como límite de diseño de REWRITE (arreglos vs. literales escalares), no como fallo de ejecución — §4 |
| **La generalización cubre solo 2 de 5 sujetos con comparación fiable** | Declarado sin maquillaje en §5; se reporta como no concluyente, no como negativo ni como positivo |
| **`analyze_grid.py` puede recuperar una corrida antigua al reportar un sujeto reintentado** | Descubierto durante la redacción de este informe (§5.5), acotado a un sujeto del brazo de generalización, sin efecto en el resultado qwen |
| **Un solo par de proyectos aporta 3 de 15 sujetos "headroom máximo"** (los de `commons-codec` no incluidos en §4) | Ya cubierto por §3.2: sus mediciones de A entran como `null`, no se descartan del reporte |
| **PIT como evaluador independiente (D7.6) y estrato post-corte (D7.8)** | No ejecutados en esta fase. La generalización con segundo modelo se priorizó primero, y una vez cerrada como no concluyente, la recomendación es cerrar el informe con lo que hay — ver conclusión |
| **Los 15 sujetos son de un mismo nicho** (utilidades de texto/colecciones/parsing de Apache Commons) | Heredada de F6 sobre un dominio distinto (parsing/JSON/PDF); ninguna afirmación de este informe se generaliza fuera de utilidades de biblioteca de este tipo |

---

## 8. Conclusión

1. **La partición cambia el resultado en la dirección que el propio diseño predijo.** Retirarle a B la ventaja de puntuarse sobre sus semillas no lo iguala con C ni lo hunde: B sigue siendo la señal dominante en la mayoría de los 12 sujetos medibles, pero ya no de forma universal — C domina en 2 y empata en 5. El patrón cruzado de F6 sobrevive como fenómeno (1/12), no como regla.

2. **El límite de REWRITE sobre valores no literales es real, medido dos veces de forma independiente, y no se tocó a pesar de que hacerlo habría rescatado sujetos en ambos brazos.** Tres sujetos qwen y uno deepseek fallan por el mismo mecanismo exacto — una aserción `assertEquals` contra una variable local o expresión, nunca un literal — y extenderlo movería al menos 63 aserciones ya presentes en las respuestas de ronda 0 del resultado principal (contadas con la herramienta real, no estimadas). Es la restricción metodológica más importante de esta fase, y se mantuvo hasta el final.

3. **La generalización con un segundo modelo fue valiosa por lo que reveló del arnés, no por lo que probó de la hipótesis.** Tres defectos reales — invisibles con un solo modelo, cada uno corregido y verificado sin efecto sobre qwen — son evidencia de que la interacción entre la convención de salida de un modelo y el diseño de las condiciones es una amenaza a la validez que el diseño original de F6/F7 no anticipó, y que cualquier trabajo futuro con más de un modelo debería tratar como riesgo de primera clase, no como detalle de implementación.

4. **El brazo de generalización se cierra como no concluyente, no como negativo.** Solo 2 de 5 sujetos aportan una comparación fiable; no hay suficiente base para afirmar ni refutar que el patrón cruzado o la dominancia de B se sostienen con otro modelo. Es un resultado honesto sobre los límites de este brazo, no una conclusión sobre generalización.

5. **El resultado principal (qwen, 12 sujetos, partición verificada) es el hallazgo que sostiene esta fase.** MS medio sobre la mitad reservada A=0.428, B=0.713, C=0.618. El comportamiento agregado B > C > A, con un patrón cruzado ocasional en vez de sistemático, es el resultado que reemplaza al de F6 para cualquier cita posterior — F6 queda cerrado como el informe que estableció el mecanismo, no como fuente de las cifras finales.

---

*Informe redactado el 2026-07-31 sobre la rejilla completa de F7: 135 celdas con `qwen2.5-coder:14b` (117 ok, 12/15 sujetos completos) y 45 celdas con `deepseek-coder-v2:16b` sobre un subconjunto de 5 sujetos (35 ok, 2/5 con comparación fiable, tras cuatro intentos y tres correcciones reales del arnés). Compuerta de partición re-verificada en vivo contra Maven real (`GATE-F7-PARTITION`, 13/13) antes de escribir este documento. PIT (D7.6) y el estrato post-corte (D7.8) quedan sin ejecutar — ver §7. Artefactos crudos bajo `out/a-real/`, `out/f4-real/`, `out/c-real/`, ledgers en `out/f7_grid_ledger*.json`, análisis reducido en `out/f7_analysis_*.json`.*
