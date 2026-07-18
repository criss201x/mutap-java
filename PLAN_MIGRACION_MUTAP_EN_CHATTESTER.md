# Plan de migración: MuTAP sobre el arnés Java de ChatTester

**Objetivo:** reimplementar el mecanismo de MuTAP (behavior repair + bucle de prompt augmentation con mutantes supervivientes) para sujetos **Java**, reutilizando el arnés de compilación/ejecución de ChatTester.
**Criterio de éxito (verificación cualitativa, no numérica):** sobre 1–2 sujetos, confirmar que
1. el behavior repair corrige valores de aserción divergentes y descarta aserciones inválidas;
2. el bucle detecta mutantes supervivientes del conjunto-señal y los inyecta en el prompt;
3. las iteraciones sucesivas fortalecen la suite (matan más mutantes del conjunto-señal ronda a ronda).

**Documentos base:** [docs/INFORME_ANALISIS_MuTAP.md](docs/INFORME_ANALISIS_MuTAP.md) e [docs/INFORME_ARQUITECTURA_CHATTESTER.md](docs/INFORME_ARQUITECTURA_CHATTESTER.md). Este plan añade el análisis de integración a nivel de código verificado el 2026-07-13.

---

## Índice

1. [Tesis de la migración](#1-tesis-de-la-migración)
2. [Qué se reutiliza de ChatTester](#2-qué-se-reutiliza-de-chattester)
3. [Qué se reimplementa de MuTAP](#3-qué-se-reimplementa-de-mutap)
4. [Qué se descarta deliberadamente](#4-qué-se-descarta-deliberadamente)
5. [La pieza nueva: el generador del conjunto-señal de mutantes](#5-la-pieza-nueva-el-generador-del-conjunto-señal-de-mutantes)
6. [Diseño detallado de los tres mecanismos a verificar](#6-diseño-detallado-de-los-tres-mecanismos-a-verificar)
7. [El orquestador (Algoritmo 1 de MuTAP, por fin codificado)](#7-el-orquestador)
8. [Sujetos propuestos para la verificación](#8-sujetos-propuestos-para-la-verificación)
9. [Protocolo de verificación cualitativa](#9-protocolo-de-verificación-cualitativa)
10. [Prerrequisitos de entorno (hallazgos reales de esta máquina)](#10-prerrequisitos-de-entorno)
11. [Riesgos y mitigaciones](#11-riesgos-y-mitigaciones)
12. [Fases de implementación con compuertas de salida](#12-fases-de-implementación-con-compuertas-de-salida)

---

## 1. Tesis de la migración

**MuTAP aporta el cerebro; ChatTester aporta el cuerpo.**

- De MuTAP se toma la **lógica algorítmica** (Algoritmos 1, 3, 4, 5 y opcionalmente 6 del paper): refinar → medir MS sobre mutantes → aumentar el prompt con UN mutante superviviente → repetir. El código Python de MuTAP **no se porta línea a línea** (contiene bugs documentados en §9 del informe y le falta el orquestador); se usa como referencia de detalles finos (criterio de kill de 3 vías, plantillas de prompt, mecánica exacta del behavior repair).
- De ChatTester se toma el **arnés ejecutable Java**: inyección del test en el proyecto Maven real vía `TestCodeShell`, `mvn test-compile`/`mvn test` como validador, parsing de logs de Maven y XMLs de Surefire, sandbox transaccional con git, extracción de contexto con JavaParser, y el bucle acotado de reparación de errores de compilación.

La correspondencia conceptual entre las dos herramientas es casi 1:1 y es lo que hace viable la migración:

| Concepto MuTAP (Python) | Equivalente en el arnés ChatTester (Java) |
|---|---|
| PUT (función Python aislada) | Método focal + su clase dentro de un proyecto Maven (`RepoData/*.json`) |
| `subprocess.run(["python3", tmp.py], timeout=10)` | `adhoc_excute()` → `mvn test-compile && mvn test` ([ChatGptTester.py:355-381](ChatTester/ExperimentCode/ChatGptTester.py#L355-L381)) |
| exit code + `"AssertionError" in stderr` | `BUILD SUCCESS` + XML de Surefire (`<failure>` vs `<error>`) ([Compile_Test_INFO.py:300-365](ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L300-L365)) |
| SyntaxFixer (re-prompt + truncado con `ast.parse`) | Bucle `compileRepair` de `IteratePred()` ([ChatGptTester.py:199-323](ChatTester/ExperimentCode/ChatGptTester.py#L199-L323)) |
| Archivo temporal con `PUT + test` | Sandbox git: `git add/commit` antes, `git restore . && git clean -fd` después |
| Mutante materializado como `.py` independiente | Mutante materializado como `.java`, **intercambiado en `src/main/java` con swap de archivo** y revertido con git |

**Decisión de lenguaje del orquestador:** el pipeline permanece en **Python** (es el arnés que ya funciona y toda su maquinaria de Maven/Surefire/git es Python); la lógica nueva que requiere AST de Java (mutador, separador de aserciones, reescritor de valores esperados) se implementa como **herramientas CLI Java junto a `Java_Analyzer/`**, siguiendo el patrón ya existente (`PublicInfo_collection.java` se invoca por `subprocess` y devuelve texto por stdout). "Reimplementar en Java" significa aquí que *la técnica opera sobre sujetos Java*, no que el orquestador deba escribirse en Java — reescribirlo todo en Java duplicaría el arnés sin aportar nada al objetivo de verificación. (Decisión revisable si se quiere un artefacto 100% Java como entregable final.)

---

## 2. Qué se reutiliza de ChatTester

Verificado contra el código real. Columna "cambios": lo mínimo que hay que tocar.

| Componente | Ubicación | Rol en la reimplementación | Cambios necesarios |
|---|---|---|---|
| **Dataset de sujetos** | `RepoData/*.json` (139+449+90 pares) | Fuente de método focal, contexto de clase, imports, `TestCodeShell`, versión de JUnit | Ninguno. Se seleccionan 1–2 entradas (ver §8) |
| **Proyectos sandbox** | `Repos/<proyecto>/` | Entorno real de compilación/ejecución | `git init` + commit inicial (**hoy NO son repos git**, ver §10) |
| **Ejecución Maven** | `adhoc_excute()`, `Compile_Test_sub_unit()`, `Compile_Test_unit()` ([ChatGptTester.py:355-485](ChatTester/ExperimentCode/ChatGptTester.py#L355-L485)) | Compilar/ejecutar test y mutantes | Extraer a módulo propio; usar la variante con `-Dtest=Clase#metodo` (`Compile_Test_unit`, línea 420) para acotar la ejecución al test generado; añadir `timeout=` al `subprocess.run` (hoy no lo tiene; MuTAP usa 10 s, aquí ~120 s por lo lento de Maven) |
| **Parser de errores de compilación** | `CompileInfo` ([Compile_Test_INFO.py:18-298](ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L18-L298)) | Alimenta el bucle de compile-repair (análogo Java del SyntaxFixer) | Ninguno funcional. Ojo: filtra por el literal `"Prompt2Testing"` en rutas (línea 94) — verificar que las rutas locales lo contengan o parametrizar |
| **Parser de Surefire** | `TestINFO.TetsINFO_deal()` ([Compile_Test_INFO.py:300-365](ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L300-L365)) | **Pieza central**: clasifica cada `<testcase>` en pass / `<failure>` / `<error>` con mensaje y línea | **Un cambio clave**: hoy enmascara el mensaje cuando `".Assert" in error_type` (líneas 352-356) para ocultar `expected vs actual`. Para el behavior repair necesitamos exactamente lo contrario → parámetro `keep_assertion_values=True` (ver §6.1) |
| **Bucle de compile-repair** | `IteratePred()` + `CompilePrompt` ([FeedbackPrompt.py:21-107](ChatTester/ExperimentCode/Deal/FeedbackPrompt.py#L21-L107)) | Equivalente Java del SyntaxFixer de MuTAP (Alg. 3): marca `<Buggy Line>`, adjunta API pública de la clase culpable, re-prompt; escala a regeneración si el nº de errores no baja | Reutilizar tal cual la lógica, extrayéndola del monolito `IteratePred` para poder invocarla como subrutina `refine_compile(test) → test_compilable` con presupuesto propio (≤3 como ChatTester) |
| **Code Analyzer** | `PublicInfo_collection.java`, `ExtractClassFromOverride.java` + JavaParser 3.24.7 vendorizado | Contexto de clase para prompts de reparación | Ninguno. Además sirve de plantilla para las herramientas nuevas (§5, §6.1) |
| **Sandbox git** | patrón `git add/commit` … `git restore ./git clean -fd` en `try/finally` | Aislamiento de cada inyección de test **y de cada swap de mutante** | Ninguno conceptual; envolverlo en un context manager para usarlo también por mutante |
| **Fachada LLM** | clase `Unit` (`method_pred_unit`, `intention_unit`, `return_code`) | Punto único de contacto con el modelo | Migrar de `openai.ChatCompletion` (v0.x, muerta) a SDK moderno (receta en §11 del informe ChatTester); `temperature=0`; conservar `return_code` como fallback pero preferir salida estructurada |
| **Escritura del test en el proyecto** | `file_write()` ([InitialPhrase_Experiment.py:159-181](ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L159-L181)) | Inyecta el método generado en el shell y lo escribe en `src/test/java` | Sustituir el `TestCodeShell` EvoSuite por un **shell JUnit4 plano** (ver riesgo R4, §11): package + imports del `RepoData` + `public class <Foo>MutapTest { //TOFILLL }` |

---

## 3. Qué se reimplementa de MuTAP

| Algoritmo / script MuTAP | Módulo nuevo | Notas de diseño |
|---|---|---|
| **Alg. 1 (orquestador)** — no existe como código en el repo original | `mutap_java/orchestrator.py` (~300 líneas) | Se escribe desde cero según el paper (§7 de este plan). Es la pieza que MuTAP nunca publicó |
| **Alg. 3, IntendedBehaviorFixer** — `Sematic_err_correction.py` | `mutap_java/behavior_repair.py` + herramienta Java `AssertionSplitter` | Ver §6.1. Se implementa la lógica *intencionada*, no la del código (que tiene el bug de truthiness `elif item == 1 or 2:` en la línea 76) |
| **Alg. 3, SyntaxFixer** | **No se reimplementa**: se mapea al compile-repair de ChatTester | El truncado por `ast.parse` no tiene análogo útil en Java (un método truncado no compila); su función la cumple la escalada a regeneración de ChatTester |
| **Alg. 4, MutationTesting** — `Mutation_Score.py:97-133` | `mutap_java/mutation_score.py` | Ver §6.2. Criterio de 3 vías idéntico; `MS = killed / (all − problematic)` |
| **Alg. 5, AugmentingPrompt** — `augmented_prompt.py` | plantilla en `mutap_java/prompts.py` | Ver §6.3. UN mutante por iteración; el AUT pasa por el mismo refinado que el IUT |
| **Prompt inicial** — `generate_test_oracle.py:10-19` | `mutap_java/prompts.py` | Adaptado a modelo de chat y a Java: se abandona el truco de completado (`def test():\n    assert`) y se usa el ensamblado de contexto de ChatTester (imports + clase focal + firmas) con la instrucción MuTAP "generate test cases (assertions) for the focal method". Sin intención (ver §4) |
| **Alg. 6, OracleMinimization** — `greedy_test_generator.py:134-217` | `mutap_java/greedy_min.py` (opcional, fase F6) | Algoritmo genérico sobre conteos; trivial de portar. No es necesario para los 3 patrones de verificación |
| **Contrato entre etapas** — CSVs con listas serializadas + `literal_eval` | JSONL por sujeto (`rounds.jsonl`, `signal_set.json`, `repairs.jsonl`) | Recomendación §11.2 del informe MuTAP: JSON estructurado en vez de listas Python dentro de celdas CSV |

---

## 4. Qué se descarta deliberadamente

**De MuTAP:** la variante few-shot con ejemplos fijos y stop-words (`few_shot_query.py` — truco de la era Codex), `llama_util/` completo (incluye el módulo faltante `llama_prompt_generator`), el baseline Pynguin, los CSVs por etapa, y sus bugs conocidos (§9 del informe: indentación de `Mutants_generation.py`, truthiness, defaults inconsistentes). MutPy no se necesita: se sustituye por el generador del §5.

**De ChatTester:**
- **El intention prompt**, apagado por defecto. Es la contribución de ChatTester, no de MuTAP; el objetivo es reproducir el patrón MuTAP, cuyo oráculo es *de regresión* (el PUT es la especificación), filosóficamente opuesto al oráculo *de intención*. Se deja como flag (`--with-intention`) para un estudio comparativo posterior — es la extensión natural de la investigación de oráculos.
- **`TestPrompt`** (regeneración de aserciones condicionada a intención, [FeedbackPrompt.py:142-190](ChatTester/ExperimentCode/Deal/FeedbackPrompt.py#L142-L190)): su lugar lo ocupa el behavior repair de MuTAP. Es exactamente el mismo hueco funcional con la política opuesta (ver §6.1).
- **`ProcesFinalResult.py`**: **importante excluirlo**. Su "reparación de aserciones huérfanas" ([ProcesFinalResult.py:106-117](ChatTester/ExperimentCode/ProcesFinalResult.py#L106-L117)) trunca el test en la aserción fallida y lo cuenta como `Test_result: 1`. Eso inflaría resultados y contaminaría la evidencia del behavior repair.
- **`CoverageCal/` (JaCoCo)**: la métrica del experimento es MS sobre el conjunto-señal, no cobertura. (Reactivable si luego se quiere replicar la crítica cobertura-vs-MS del paper de MuTAP.)

---

## 5. La pieza nueva: el generador del conjunto-señal de mutantes

Es la única pieza sin equivalente en ninguno de los dos repos. Tres opciones evaluadas:

| Opción | A favor | En contra |
|---|---|---|
| **A. Mutador propio con JavaParser** (recomendada) | Fidelidad total a MuTAP: cada mutante materializado como `.java` completo, con el fuente mutado disponible textualmente para el prompt (el componente SM del Alg. 5). JavaParser 3.24.7 ya está vendorizado en `Java_Analyzer/`. Control del alcance: **solo se muta el método focal**, que es exactamente lo que define el conjunto-señal. Cero riesgo de integración con proyectos JDK-8 antiguos | Hay que escribirlo (~300–400 líneas Java). Menos operadores que una herramienta madura |
| B. PIT (pitest) | Motor maduro; un solo `mvn pitest:mutationCoverage` mide killed/survived de toda la suite | No materializa el fuente mutado (solo descripción + línea); requiere JDK moderno ejecutando proyectos viejos con runner EvoSuite — riesgo alto; el bucle necesita ejecutar mutantes *uno a uno* bajo nuestro criterio de 3 vías, que PIT no expone |
| C. Major | Materializa mutantes (estándar en investigación, Defects4J) | Toolchain acoplado a versiones concretas de javac; añade una dependencia externa frágil para un beneficio que A ya da |

**Decisión: Opción A**, con PIT como *cross-check* opcional en F6 (verificar con un motor independiente que los verdictos survived/killed del conjunto-señal son razonables).

**Especificación del mutador (`Java_Analyzer/src/main/java/FocalMethodMutator.java`):**

- Entrada: ruta del `.java` de la clase focal + firma del método focal (`Method_statement` del RepoData).
- Operadores (subconjunto de la Tabla 1 de MuTAP aplicable a Java, un operador por mutante):
  - **AOR**: `+ − * / %` intercambiados sobre `BinaryExpr` aritméticas.
  - **ROR**: `< <= > >= == !=` intercambiados (por cada operador relacional, sus reemplazos estándar).
  - **COI/COD**: negar la condición de `if`/`while` (envolver en `!(...)`) / eliminar un `!` existente.
  - **LCR**: `&& ↔ ||`.
  - **ASR**: `+= −= *= /=` intercambiados.
  - (AOD, SIR, EHD, EXS son Python-específicos o de baja aplicabilidad; se omiten en v1.)
- Salida: por cada punto de mutación, el archivo completo de la clase con esa única modificación (`Mutants/<Clase>_<metodo>_m<i>.java`) + una entrada en `signal_set.json`: `{id, operador, linea, original, mutado, metodo_mutado_fuente}`.
- **Filtro de mutantes nonatos:** tras generar, compilar cada mutante una vez (swap + `mvn test-compile` + restore); los que no compilan se excluyen del conjunto-señal. (En Python esto no existía porque todo mutante MutPy es "ejecutable"; en Java la compilación es un paso real.)
- El conjunto-señal se **congela** tras la generación: mismas rondas, mismos mutantes → las rondas son comparables entre sí, que es lo que exige el patrón de verificación 3.

---

## 6. Diseño detallado de los tres mecanismos a verificar

### 6.1 Behavior repair (IntendedBehaviorFixer → Java)

Mecánica de MuTAP a reproducir (Alg. 3, líneas 20-28 + `Sematic_err_correction.py`): ejecutar cada aserción individualmente contra el PUT **original**; si pasa → conservar; si falla por aserción → reescribir el valor esperado con la salida real del PUT; si lanza otra excepción → **descartar** la aserción.

Adaptación Java en tres pasos:

**(a) Separar aserciones — herramienta Java `AssertionSplitter`.** Parsea el método de test generado con JavaParser y clasifica cada statement: aserción (`assertEquals`, `assertTrue`, `assertFalse`, `assertNull`, `assertNotNull`, `assertSame`, `assertArrayEquals`, `fail`) o prefijo (todo lo demás). Emite una **clase sonda** con un `@Test` por aserción: `probe_i() = {statements de prefijo previos a la aserción i} + {aserción i}`. Esto es el análogo exacto de "correr cada assert individualmente", con una ventaja sobre MuTAP: una sola pasada de `mvn test -Dtest=ProbeClass` da el veredicto de TODAS las aserciones a la vez (Surefire reporta por `<testcase>`), en vez de N subprocesos. Y usa AST real en vez del `.split('==')` frágil del original — mejora ya identificada como pendiente en el informe (§13).

**(b) Clasificar y reparar — `behavior_repair.py`.** Con el `TestINFO` modificado (sin máscara de aserciones):

| Resultado del `<testcase>` sonda | Código MuTAP | Acción |
|---|---|---|
| pass | 0 | conservar aserción tal cual |
| `<failure>` (`java.lang.AssertionError` / `org.junit.ComparisonFailure`) | 1 | **reparar**: extraer el valor real del mensaje `expected:<X> but was:<Y>` y reescribir el literal esperado de la aserción vía JavaParser (`assertEquals(Y', expr)`; para `assertTrue(expr)` fallida → `assertFalse(expr)` y viceversa) |
| `<error>` (cualquier otra excepción en la propia aserción) | 2 | **descartar** la aserción |
| timeout del subproceso Maven | 3 | descartar |

- La reescritura por mensaje de Surefire cubre primitivos, `String` y tipos con `toString` legible — la **misma limitación que MuTAP reconoce** en §5.4 del paper ("aserciones primitivas"); los sujetos del §8 se eligieron para caer dentro de ella. Fallback documentado (v2): sonda con `System.out.println(expr)` capturando stdout, el mecanismo literal de MuTAP.
- Si el `<error>` ocurre en el *prefijo* (no en la aserción), la sonda entera es inválida → cuenta como descarte y, si ninguna sonda sobrevive, se re-genera el test (acotado, como tarea "problemática" de MuTAP).
- Salida: método de test reconstruido (prefijo + aserciones conservadas/reparadas) = **IUT**, más un registro `repairs.jsonl`: `{assert_original, veredicto, assert_final}` — la evidencia directa del patrón de verificación 1.

**Nota conceptual (documentarla en el informe final):** este mecanismo **invierte a propósito** la decisión de diseño de ChatTester de ocultar `expected vs actual` ([Compile_Test_INFO.py:352-356](ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L352-L356)). ChatTester lo oculta para evitar oráculos tautológicos y obligar a razonar desde la intención; MuTAP lo usa porque su oráculo es de regresión (el PUT es la especificación) y la tautología respecto al PUT es exactamente lo que busca — el juez de calidad no es la corrección semántica del assert sino su capacidad de matar mutantes. Tener ambas políticas implementadas sobre el mismo arnés es en sí un resultado útil para la investigación de oráculos.

### 6.2 Criterio muerto / superviviente / problemático (Alg. 4 → Maven+Surefire)

Réplica del criterio de `Mutation_Score.py:97-133`, sustituyendo el subproceso Python por el arnés:

```
por cada mutante m del conjunto-señal (vivo hasta ahora):
    swap: copiar Mutants/..._m<i>.java sobre src/main/java/<Clase>.java
    mvn test -Dtest=<TestClass> (con timeout)          ← Compile_Test_unit ya soporta -Dtest
    ├─ BUILD SUCCESS (todos los tests pasan)      → m SOBREVIVE
    ├─ Surefire <failure> en algún testcase       → m MUERTO   (falla por aserción)
    ├─ Surefire <error> en algún testcase         → m PROBLEMÁTICO (excluir del denominador)
    └─ timeout                                    → m PROBLEMÁTICO
    restore: git restore . && git clean -fd
MS = muertos / (|señal| − problemáticos)
```

Fidelidad clave: igual que en MuTAP, **solo la falla por aserción cuenta como kill**. Un mutante que revienta con `NullPointerException` bajo el test es problemático, no muerto (el original lo excluye del denominador; mantener esa convención y registrarla, porque es una decisión discutible que conviene poder defender).

Coste: cada medición de MS ≈ |vivos| × (mvn test acotado ~20–40 s). Con un conjunto-señal de 15–30 mutantes, una ronda ≈ 10–20 min. Mitigaciones: `-Dtest` (ya), `-o` offline tras el primer build, no hacer `clean` entre swaps (Maven recompila incrementalmente solo la clase intercambiada).

### 6.3 Bucle de augmentación (Alg. 5 → prompt Java)

Plantilla (traducción fiel de `augmented_prompt.py:7-23` + estructura del Alg. 5: `CONCAT(initial_prompt, IUT, INS₃, SM, INS₄)`), corrigiendo el typo "pervious" del original (no es load-bearing):

```
{contexto de clase: imports + declaración + campos + constructores}   ← ensamblado ChatTester
# Focal method
{método focal SIN mutar}

# Current test method
{IUT + AUTs acumulados}

# Instruction
The previous test method cannot detect the change in the following code snippet
(a mutated version of the focal method):
```java
{fuente del método focal mutado, del signal_set.json}
```
Generate a new JUnit4 test method that detects the fault in the mutated code
(it must fail on the mutated version and pass on the original focal method).
The generated code should be enclosed within ``` ```.
```

Reglas del bucle, tomadas del Alg. 5 y §3.4 del paper:
- **UN mutante superviviente por iteración** (`surviving.pop()`), no todos juntos.
- Cada AUT crudo pasa por **el mismo refinado que el IUT**: compile-repair (≤3) + behavior repair **contra el PUT original**. Esta es la sutileza que hace funcionar el mecanismo y hay que preservarla: el behavior repair re-ancla los valores esperados del AUT a la salida del PUT real, de modo que el AUT pasa sobre el original y (si apunta bien) falla sobre el mutante — lo mata sin haberse vuelto tautológico *respecto al mutante*.
- El AUT refinado se **añade** a la suite (append, no reemplazo) y se re-mide el MS de la suite completa sobre TODO el conjunto-señal.
- Cada mutante superviviente se usa **una sola vez** como semilla de prompt (se marca `usado`), aunque siga vivo.

---

## 7. El orquestador

Pseudocódigo de `orchestrator.py` (la codificación del Algoritmo 1 que MuTAP nunca publicó), por sujeto:

```
0. setup: git commit de seguridad en Repos/<p>; cargar entrada RepoData; construir shell JUnit plano
1. señal:  FocalMethodMutator → mutantes; filtrar nonatos; congelar signal_set.json
2. gen:    prompt inicial → LLM (reintentos ≤10 si sin 'assert'+nombre focal, criterio §4.1.1 MuTAP)
3. refine: compile-repair (≤3, ChatTester) → behavior repair (§6.1) → IUT ; log repairs.jsonl
4. MS:     medir sobre conjunto-señal (§6.2) → {muertos, vivos, problemáticos, MS} ; log ronda 0
5. loop:   mientras MS < 100% y queden vivos no usados y ronda < R_max (p.ej. 10):
              SM ← pop(vivos_no_usados)
              prompt aumentado (§6.3) → LLM → AUT crudo
              AUT ← refine(AUT crudo)          # mismo paso 3, contra el PUT original
              suite ← suite + AUT
              re-medir MS sobre todo el conjunto-señal ; log ronda i (mutante usado, kills nuevos, MS)
6. (F6 opcional) minimización greedy (Alg. 6) → FUT
7. teardown: git restore/clean
```

Presupuestos: reintentos LLM ≤10 por prompt (paper §4.1.1); compile-repair ≤3 por generación (ChatTester); `R_max` rondas de augmentación ≈ 10 (el conjunto-señal de un método pequeño no da para más); timeout Maven 120 s. Todos los prompts y respuestas se persisten (patrón `RepairProcess/*.txt` de ChatTester — trazabilidad total).

Artefacto por ronda en `rounds.jsonl`:
```json
{"round": 2, "mutant_used": "m7", "new_test": "testIsNumber_m7",
 "repairs": {"kept": 1, "fixed": 1, "dropped": 0},
 "killed": ["m1","m3","m7","m9"], "survived": ["m4","m11"], "problematic": ["m2"],
 "ms": 0.66}
```

---

## 8. Sujetos propuestos para la verificación

Criterios: método puro y determinista, retorno primitivo/`String` (para que la reparación por `expected/but was` aplique), rico en puntos de mutación AOR/ROR/COI/LCR, sin IO/red/estado. Barrido hecho sobre los tres `RepoData`:

**Sujeto 1 (principal): `Strings.isNumber(String)` — Zappos_zappos-json, JUnit 4.**
`public static boolean isNumber(String s)`: null-check, `s.length() == 0`, `charAt(0) != '-'`, bucle `i < s.length()`, contador `decimal == 1`, `c == '.'`. Estático y puro; ~12–20 mutantes ROR/COI/AOR esperables; los asserts son `assertTrue/assertFalse(isNumber("..."))` — el caso ideal para observar reparación de booleanos divergentes y el kill diferencial por mutante (p.ej. el mutante `i = 1 → i = 0` del bucle solo lo mata un test con un string que empiece por dígito y tenga un no-dígito después: perfecto para ver al bucle "aprender").

**Sujeto 2 (secundario): `MapUtils.toString(Map<K,V>)` — sachin-handiekar_jInstagram, JUnit 4.**
Estático, puro, retorno `String` (repara vía `ComparisonFailure` con expected/actual textual), con dos guardas (`null → ""`, `isEmpty → "{}"`) y construcción con `substring(1)` — mutantes COI en las guardas y AOR en el índice del substring. Segundo proyecto Maven distinto → demuestra que el arnés no está sobreajustado a Zappos.

(Reserva: `Rectangle.verticalOverlapRatio(Rectangle)` en tabula-java, si se quiere un tercer caso con aritmética `float`.)

---

## 9. Protocolo de verificación cualitativa

Cada patrón se confirma con evidencia materializada en los artefactos del §7, sin depender de números absolutos:

**Patrón 1 — behavior repair.** En la corrida real, si el LLM no comete errores de oráculo espontáneamente, **inyectar dos casos de control** antes de la corrida (paso F3): (a) un test manual con `assertTrue(Strings.isNumber("12.3.4"))` (valor divergente: el PUT devuelve `false`) → el módulo debe voltearlo a `assertFalse`; (b) un assert que lance excepción (`assertTrue(Strings.isNumber(null).booleanValue()...)` o prefijo con NPE) → debe descartarse. Evidencia: entradas correspondientes en `repairs.jsonl` con `veredicto ∈ {fixed, dropped}` y el diff assert_original → assert_final. En la corrida con LLM, reportar el conteo natural de cada veredicto.

**Patrón 2 — detección e inyección de supervivientes.** Evidencia: en `rounds.jsonl`, la ronda i lista `survived` no vacío; el prompt persistido de la ronda i+1 contiene el fuente mutado de exactamente uno de esos IDs; el mutante queda marcado `usado`. Verificación cruzada: el snippet en el prompt coincide con `signal_set.json[id].metodo_mutado_fuente`.

**Patrón 3 — fortalecimiento ronda a ronda.** Evidencia: la serie `ms` por ronda es no-decreciente y con al menos un incremento estricto; el conjunto `killed` de la ronda i es superconjunto del de la ronda i−1 (el conjunto-señal está congelado, así que esto es directamente comprobable). Nota honesta a preasumir: el paper admite que hasta ~27% de mutantes usados no aportan MS — rondas planas son consistentes con la fuente, no un fallo; y si el conjunto-señal contiene mutantes equivalentes, MS=100% puede ser inalcanzable — el bucle termina por agotamiento de supervivientes no usados, que es exactamente la condición de parada del Alg. 5 (línea 8).

---

## 10. Prerrequisitos de entorno

Hallazgos reales de esta máquina (2026-07-13), a resolver en la fase F0:

1. **Maven no está instalado** (`mvn: orden no encontrada`). Instalar (apt o tarball).
2. **Solo hay JDK 25** (`/usr/bin/java`). Los tres proyectos son de la era JDK 8: tabula-java fija `<source>1.8`; Zappos no declara source/target (default antiguo del compiler-plugin, que JDK 25 rechaza). Instalar un **JDK 8 (Temurin) o como mínimo 11** y apuntar el `java_home` de los scripts (los `# TODO` de [InitialPhrase_Experiment.py:19](ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L19) y [ChatGptTester.py:22](ChatTester/ExperimentCode/ChatGptTester.py#L22)).
3. **`Repos/<proyecto>` NO son repos git** (verificado: no hay `.git`; el informe asumía que sí). El sandbox transaccional depende de ello → `git init && git add . && git commit` en cada uno antes de nada.
4. **Locale inglés**: ya lo fuerza `JAVA_TOOL_OPTIONS='-Duser.language=en -Duser.country=US'` en ambos scripts; conservarlo (el parser de Maven depende de literales en inglés).
5. **SDK LLM**: el código usa `openai.ChatCompletion` v0.x (muerta). Migrar `Unit` al SDK vigente elegido; `temperature=0`.
6. **Primer build online**: `mvn test` en cada proyecto prístino para cachear dependencias (incluye `evosuite-standalone-runtime` de los tests originales) y confirmar línea base verde. Después puede trabajarse con `-o`.

---

## 11. Riesgos y mitigaciones

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | Los proyectos 2015-2017 no compilan con los JDK disponibles | F0 lo verifica antes de escribir una línea de pipeline; JDK 8 real como plan A; si un proyecto no levanta, hay tres para elegir y el diseño solo necesita uno |
| R2 | Reparación de valores esperados falla con tipos sin `toString` útil | Sujetos elegidos con retorno `boolean`/`String` (§8); fallback `println`-capture documentado como v2; aserción irreparable → descartar (política MuTAP para tipos no soportados) |
| R3 | Coste de pared: ~30 s por invocación Maven × mutantes × rondas | `-Dtest` acotado, sin `clean`, `-o`; conjunto-señal pequeño (≤30); es una corrida de verificación, no un benchmark |
| R4 | El shell EvoSuite (`@RunWith(EvoRunner)` + scaffolding) añade fragilidad (separate classloaders, VFS) al ejecutar bajo Surefire y confunde los reports | Shell JUnit4 plano propio (§2, última fila); los tests EvoSuite originales del proyecto no se tocan y se excluyen de la ejecución vía `-Dtest=<NuestraClase>` |
| R5 | Mutantes que no compilan (nonatos) rompen la medición | Filtro de compilación en la generación del conjunto-señal (§5) |
| R6 | Mutantes equivalentes → MS=100% inalcanzable | Esperado y contemplado por el Alg. 5 (parada por agotamiento); documentar en la evidencia |
| R7 | No-determinismo del LLM entre rondas/corridas | `temperature=0`; conjunto-señal congelado; prompts/respuestas persistidos; repetir la corrida ≥2 veces para el informe (práctica del paper ChatTester) |
| R8 | El parser de compilación filtra por el literal `"Prompt2Testing"` en rutas ([Compile_Test_INFO.py:94](ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L94)) y las rutas de `RepoData` son absolutas de la máquina del autor (`/Users/zhi/...`) | Parametrizar el literal y re-basar `project_path`/`TestInfo` a rutas locales al cargar el JSON (solo se usan como claves relativas + nombre de archivo) |

---

## 12. Fases de implementación con compuertas de salida

| Fase | Contenido | Compuerta (no avanzar sin esto) |
|---|---|---|
| **F0 — Entorno** | Maven + JDK 8/11; `git init` en `Repos/*`; migrar `Unit` al SDK LLM; smoke test del LLM | `mvn test` verde en Zappos prístino; una llamada LLM devuelve un método Java parseable |
| **F1 — Arnés mínimo sin LLM** | Shell JUnit plano; inyectar un test *escrito a mano* para `isNumber`; `adhoc_excute` acotado con `-Dtest`; `TestINFO` sin máscara | Con 3 tests sintéticos (pasa / falla-assert / lanza-excepción), la clasificación pass/failure/error y la extracción de `expected/but was` son correctas |
| **F2 — Conjunto-señal + MS** | `FocalMethodMutator`; filtro de nonatos; `mutation_score.py` con swap+git | Mutantes de `isNumber` materializados y compilables; el criterio 3-vías coincide con la verificación manual de 3 mutantes elegidos a mano |
| **F3 — Behavior repair** | `AssertionSplitter` + `behavior_repair.py` + casos de control del §9 | Los dos casos de control (valor divergente → corregido; excepción → descartado) quedan registrados en `repairs.jsonl` — **evidencia del patrón 1** |
| **F4 — Bucle completo** | Prompt inicial + orquestador + prompt aumentado; persistencia de rondas y prompts | Corrida end-to-end sobre `isNumber` con `rounds.jsonl` completo y prompts trazados — **evidencia de los patrones 2 y 3** |
| **F5 — Verificación** | Corrida ×2 sobre los 2 sujetos; redacción del informe de evidencia contra el §9 | Los 3 patrones confirmados o desviaciones explicadas contra la fuente |
| **F6 — Opcional** | Minimización greedy (Alg. 6); cross-check con PIT; flag `--with-intention` para el estudio comparativo de oráculos | — |

Orden de tamaño del código nuevo: `FocalMethodMutator` ~350 líneas Java, `AssertionSplitter` ~250 líneas Java, `behavior_repair.py` ~150, `mutation_score.py` ~120, `orchestrator.py` + `prompts.py` ~350, adaptaciones a módulos ChatTester ~100. Total ≈ 1.300 líneas, de las cuales el arnés reutilizado ahorra las ~2.000 que ChatTester ya resolvió (Maven, parsers, sandbox, contexto).

---

*Plan elaborado a partir de la lectura directa de: `Sematic_err_correction.py`, `Mutation_Score.py`, `augmented_prompt.py` (MuTAP); `InitialPhrase_Experiment.py`, `ChatGptTester.py`, `Compile_Test_INFO.py`, `FeedbackPrompt.py`, `ProcesFinalResult.py`, `RepoData/*.json`, `Repos/*/pom.xml` (ChatTester); y las páginas 5–8 del paper de MuTAP (Algoritmos 3–6, Tabla 1). Referencias de línea verificadas al 2026-07-13.*
