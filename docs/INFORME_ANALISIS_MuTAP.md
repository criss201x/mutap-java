# Informe de análisis: MuTAP

**Repo:** github.com/ExpertiseModel/MuTAP
**Paper:** Dakhel et al., "Effective Test Generation Using Pre-trained Large Language Models and Mutation Testing", arXiv:2308.16557 (Information and Software Technology, 2024)
**Fecha del análisis:** 2026-07-13
**Objetivo del estudio:** entender la mecánica del experimento para replicarlo en otra investigación y evaluar viabilidad de reimplementación en otro lenguaje.

---

## Índice

1. [Visión general](#1-visión-general)
2. [Glosario](#2-glosario)
3. [Mecánica del experimento (Algoritmo 1)](#3-mecánica-del-experimento-algoritmo-1)
4. [Mapa paper ↔ código](#4-mapa-paper--código)
5. [Arquitectura en profundidad](#5-arquitectura-en-profundidad)
6. [Detalles de implementación que el paper no cuenta](#6-detalles-de-implementación-que-el-paper-no-cuenta)
7. [Estructura de directorios y datos](#7-estructura-de-directorios-y-datos)
8. [Instrucciones de uso](#8-instrucciones-de-uso)
9. [Bugs y advertencias — el repo no corre tal cual](#9-bugs-y-advertencias--el-repo-no-corre-tal-cual)
10. [Patrones y decisiones de diseño](#10-patrones-y-decisiones-de-diseño)
11. [Guía de migración a otro lenguaje](#11-guía-de-migración-a-otro-lenguaje)
12. [Resultados del paper (referencia rápida)](#12-resultados-del-paper-referencia-rápida)
13. [Preguntas abiertas / próximos pasos](#13-preguntas-abiertas--próximos-pasos)

---

## 1. Visión general

MuTAP genera **oráculos de prueba** (aserciones `assert f(x) == y`) usando un LLM, y usa **mutation testing** como juez de calidad y como fuente de retroalimentación. La tesis del paper es que la cobertura de código correlaciona débilmente con la capacidad de detectar bugs; el Mutation Score (MS) es una métrica mejor, y además los mutantes que sobreviven son información *accionable* que se puede devolver al LLM para que mejore sus propios tests.

**Idea central en una frase:** el LLM genera tests → MutPy inyecta bugs artificiales (mutantes) en la función → si algún mutante sobrevive (el test no lo detecta), se le muestra ese mutante al LLM pidiéndole un test que lo cace → se repite hasta matar todos los mutantes o agotarlos → se minimizan las aserciones redundantes.

**Inputs y outputs:**

| | Qué es | Ejemplo de ruta |
|---|---|---|
| Input | Función Python sin documentación (el PUT = Program Under Test) | `HumanEval/Testing_HumanEval/92/script_NDS_92.py` |
| Output final (FUT) | Test con ~2-3 aserciones que matan (casi) todos los mutantes | `.../Codex/T_O_NDS_mut_all_greedy.py` |
| Subproductos | Mutantes materializados, CSVs de métricas por etapa | `.../Mutants/`, `*.csv` |

**Dependencia principal real (no la del `requirements.txt`):** MutPy (`mut.py`, invocado por shell) es la pieza insustituible — sin motor de mutación no hay experimento. El LLM es intercambiable por diseño (el paper lo usa con Codex y llama-2-chat indistintamente). `requirements.txt` solo lista `pandas` y `openai`, lo cual es engañoso: falta `mutpy`, `transformers`, `torch`, `pynguin`.

**Arquitectura de carpetas:**

```
MuTAP/
├── MuTAP/              ← pipeline principal (7 scripts CLI + helpers)
├── llama_util/         ← variante con llama-2-chat (roles system/user/assistant)
├── utils/              ← baseline Pynguin + lectores de datasets
├── HumanEval/          ← dataset 1 (164 funciones) + few_shot_query.py + datos ya generados de ejemplo
├── Refactory/           ← dataset 2 (1710 programas buggy de estudiantes, 5 enunciados)
├── Data/                ← resultados congelados del paper (.jsonl.gz)
└── *.png, *.pdf         ← diagramas y el paper
```

> Nota de exploración: el repo local **ya contiene datos generados de ejemplo** en `HumanEval/Testing_HumanEval/92/` (Codex/, Mutants/, Pynguin/, llama/, y los `.py` finales). Sirve para inspeccionar el formato de salida de cada etapa sin tener que correr nada.

---

## 2. Glosario

Sin este glosario el paper es ilegible — las siglas se introducen una vez y se usan sin explicar después.

| Sigla | Significado | Dónde aparece |
|---|---|---|
| **PUT** | Program Under Test — la función Python a testear | entrada de todo el pipeline |
| **LLMC** | LLM Component — el modelo usado (Codex o llama-2-chat) | §3, Fig. 2 del paper |
| **IUT** | Initial Unit Test — tests del prompt inicial, ya refinados (sintaxis + comportamiento) | salida de los pasos 1–2 |
| **AUT** | Augmented Unit Test — nuevos tests generados a partir de un mutante sobreviviente | salida del paso 5 |
| **FUT** | Final Unit Test — IUT+AUT tras la minimización greedy | salida final del pipeline |
| **MS** | Mutation Score = mutantes muertos / total de mutantes | métrica central del paper |
| **Mutante muerto / sobreviviente** | el test falla sobre el mutante (lo detecta) / el test pasa (no lo detecta) | §3.3 |
| **INS₁…INS₄, INSfix** | las instrucciones en lenguaje natural que arman cada prompt | Algoritmos 1–5 |
| **SM₀, SM₁...** | "Survived Mutant" i-ésimo usado para aumentar el prompt | Fig. 1 |

---

## 3. Mecánica del experimento (Algoritmo 1)

```
PUT ──► [1] Prompt inicial (zero-shot o few-shot) ──► LLM ──► tests crudos
            │
            ▼
        [2] Refinamiento
            ├─ Syntax Fixer: re-prompt al LLM; si persiste, borrar líneas con ast.parse
            └─ Intended Behavior Repair: ejecutar cada assert contra el PUT;
               si falla, reemplazar el valor esperado por la salida REAL del PUT
            │
            ▼  IUT
        [3] MutPy genera mutantes del PUT (un operador a la vez: AOR, ROR, COI...)
            │
            ▼
        [4] Ejecutar IUT sobre cada mutante ──► MS + lista de sobrevivientes
            │
            ├─ MS = 100% ──────────────────────────────┐
            ▼ MS < 100%                                │
        [5] Prompt aumentado = prompt inicial + IUT    │
            + "test() no detecta el fallo en:" + UN mutante sobreviviente
            + "genera un test que lo detecte" ──► LLM ──► nuevo test
            (se repite por cada mutante sobreviviente, uno a la vez,
             re-pasando por [2] y [4] cada vez)        │
            │                                          │
            ▼                                          ▼
        [6] Merge IUT + todos los AUT          [7] Minimización greedy:
                                                   ordenar asserts por mutantes que matan,
                                                   añadir solo los que suben el MS ──► FUT
```

**Dos sutilezas conceptuales clave:**

1. **El paso 2b convierte los tests en oráculos de regresión.** Como no hay descripción en lenguaje natural del PUT, MuTAP asume que *el PUT es la especificación*. Si el LLM escribe `assert f(2,2) == 5` y `f(2,2)` en realidad devuelve `4`, MuTAP no descarta el assert: ejecuta el PUT y lo corrige a `== 4`. Esto es potente porque funciona sin documentación, pero tiene un límite fundamental: **es ciego a bugs que ya existían en el PUT original**, porque el propio PUT dicta qué es "correcto".

2. **Un mutante por iteración, no todos juntos.** El paper (§3.4) lo justifica así: (a) un test nuevo a veces mata varios mutantes de golpe sin necesidad de tratarlos todos; (b) el prompt tiene límite de ~4k tokens. La Figura 3 del paper muestra que el orden de los mutantes no importa demasiado y que ~90% de la ganancia de MS se logra usando solo la mitad de los mutantes disponibles.

---

## 4. Mapa paper ↔ código

| Paso | Algoritmo (paper) | Script | Qué hace en la práctica |
|---|---|---|---|
| 1 | Alg. 2 + SyntaxFixer (Alg. 3) | `MuTAP/generate_test_oracle.py` | prompt inicial, llamada al LLM, reintentos, fix sintáctico |
| 2 | IntendedBehaviorFixer (Alg. 3) | `MuTAP/Sematic_err_correction.py` | ejecuta asserts, reescribe valores esperados |
| 3 | MutPy (§4.1.5) | `MuTAP/Mutants_generation.py` | corre `mut.py`, parsea su salida y materializa cada mutante como `.py` |
| 4 | Alg. 4 | `MuTAP/Mutation_Score.py` | ejecuta tests sobre cada mutante, calcula MS, CSV con sobrevivientes |
| 5 | Alg. 5 | `MuTAP/augmented_prompt.py` | construye el prompt aumentado por cada mutante sobreviviente |
| 6 | (implícito en Alg. 5, `IUT.append`) | `MuTAP/Merge_all_mut.py` | concatena asserts de IUT + AUTs |
| 7 | Alg. 6 | `MuTAP/greedy_test_generator.py` | minimización greedy de aserciones |
| — | llama-2-chat (§4.1.3) | `llama_util/` | variante con roles system/user/assistant vía HuggingFace/transformers |
| — | Baseline Pynguin (§4.1.2) | `utils/pynguin_*.py` | generación y ejecución de tests Pynguin sobre los mismos mutantes |

**Hallazgo central:** el bucle del Algoritmo 1 (el `while` que re-prompt-ea hasta MS=100% o sin sobrevivientes) **no existe como código ejecutable**. El README lo confirma: replicar una tarea significa ejecutar 7 comandos a mano en orden. `augmented_prompt.py` genera *una sola ronda* de AUTs (uno por mutante sobreviviente conocido en ese momento) y termina — no vuelve a medir el MS ni relanza el ciclo. El código es referencia de los *detalles sucios* (prompts exactos, criterios de kill, manejo de timeouts); el paper es la fuente de verdad conceptual del algoritmo completo.

---

## 5. Arquitectura en profundidad

### 5.1 Diagrama de flujo de datos

```
                          ┌─────────────────────────────────────────────┐
                          │  ESTADO COMPARTIDO = SISTEMA DE ARCHIVOS      │
                          │  (no hay memoria en RAM entre etapas)         │
                          └─────────────────────────────────────────────┘

   PUT (función.py)
        │
        ▼
 ┌──────────────────────┐
 │ 1. generate_test_    │  escribe → test_oracle_NDS_.py, T_O_..synxfixed_.py
 │    oracle.py         │
 │  ├ initalPromptGen   │
 │  ├ call_LLMs ────────┼──► OpenAI API
 │  └ synxtaxfixer      │
 └──────────────────────┘
        │ (lee synxfixed)
        ▼
 ┌──────────────────────┐
 │ 2. Sematic_err_      │  escribe → T_O_..semticfixed_.py   ← esto es el IUT
 │    correction.py     │
 │  └ check_test_oracle │  (ejecuta asserts vs PUT)
 │    _sematic           │
 └──────────────────────┘
        │
        ▼
 ┌──────────────────────┐
 │ 3. Mutants_gen.py    │ ──► mut.py (shell)
 │  ├ Generate_Mutants  │
 │  └ Seperate_Mutants  │  escribe → mutant_<n>_<i>.py × N
 └──────────────────────┘
        │
        ▼
 ┌──────────────────────┐
 │ 4. Mutation_Score.py │  ejecuta cada test vs cada mutante
 │  └ MS_generator      │  escribe → CSV: {MS, lst_survived, ...}
 └──────────────────────┘
        │ MS < 100%?
        ├── NO ──────────────────► (salta directo a 6/7)
        ▼ SÍ
 ┌──────────────────────┐
 │ 5. augmented_prompt  │  lee CSV (literal_eval de lst_survived)
 │  ├ mutatePromptGen   │ ──► LLM
 │  └ (1 mutante/vez)   │  escribe → test_oracle_..Mut_<j>.py  (AUT)
 └──────────────────────┘
        │
        ▼
 ┌──────────────────────┐
 │ 6. Merge_all_mut.py  │  fusiona IUT + AUTs → un solo archivo
 └──────────────────────┘
        │
        ▼
 ┌──────────────────────┐
 │ 7. greedy_test_gen   │  ordena asserts por # mutantes muertos,
 │  ├ separate_asserts  │  añade solo los que suben el MS
 │  └ filter_greedily   │  escribe → ...greedy.py  ← FUT (salida final)
 └──────────────────────┘
```

### 5.2 El insight arquitectónico más importante

**El estado compartido entre etapas es el sistema de archivos, no memoria de proceso.** No hay un objeto `Pipeline`, no hay una clase `MuTAP`. Cada script:

1. Reconstruye rutas por convención (`os.path.join(getcwd(), DATASET, "Testing_"+DATASET, ...)`).
2. Lee archivos de texto que dejó la etapa anterior.
3. Hace su trabajo.
4. Escribe archivos de salida + un CSV de métricas.

Como *arquitectura de investigación* es razonable: cada etapa es re-ejecutable en aislamiento, inspeccionable a mano, y resistente a fallos (si el paso 4 crashea no se pierde el paso 3). Como *software de producción* es frágil: acoplamiento por strings de rutas, sin tipos, sin contrato explícito entre etapas salvo "el CSV tiene estas columnas". Para migración, esto es una ventaja: **la comunicación por archivos hace que cada etapa sea portable de forma independiente** — se podría reescribir una sola etapa en otro lenguaje sin tocar el resto, mientras se respete el formato de archivos.

### 5.3 Cómo interactúan los módulos

El acoplamiento por `import` es casi nulo:

- `augmented_prompt.py` importa `call_LLMs` de `generate_test_oracle.py` — el único import cruzado real del pipeline principal.
- Cada script define sus propios helpers de prompt (`*PromptGenerator`) internamente, sin compartir código con los demás.
- `llama_util/chat_completion_inital.py` importa `llama_prompt_generator`, módulo que **no existe en el repo** (falta reconstruirlo desde `chat_utils.py` y `prompt_example.txt`).

El acoplamiento real es por **formato de datos en disco**: el paso 5 sabe que el paso 4 dejó un CSV con una columna `lst_survived` que contiene una lista Python serializada como texto, y la deserializa con `ast.literal_eval` (`augmented_prompt.py:80`). Ese es el contrato entre etapas, y es implícito y frágil (no hay schema ni validación).

---

## 6. Detalles de implementación que el paper no cuenta

### Prompts exactos

**Zero-shot** (`generate_test_oracle.py:10-19`):
```
 Generate test cases for
```python
{PUT}

# test case
def test():
    assert
```
El prompt termina deliberadamente en `def test():\n    assert` — el LLM solo *completa* las aserciones. Esto es una técnica de la era de modelos de **completado** (Codex), no de chat; con un modelo de chat moderno este truco es innecesario.

**Few-shot** (`HumanEval/few_shot_query.py`): usa 2 ejemplos fijos (una función `triangle` y `has_close_elements`) delimitados con `#<code>`/`#<test>`, iguales para *todas* las tareas — no son ejemplos seleccionados por tarea.

**Prompt aumentado** (`augmented_prompt.py:7-23`): recibe como `function_to_test` el archivo IUT completo (PUT + tests ya generados), así que implícitamente incluye el IUT como pide el Algoritmo 5, y añade:

> *"The pervious test case cannot detect the change in the following code snippet: {mutante}. Generate a new test case to test the fault in pervious code."*

(sí, "pervious" con typo — así corrió el experimento real, documentado tal cual en `prompt_example.txt`).

Para llama-2-chat, el mismo contenido se reparte en **roles** en vez de un solo bloque de texto: el IUT se pasa como turno del **assistant** (`chat_utils.py:39-47`), lo cual según §5.3 del paper reduce que el modelo repita tests ya vistos y aumenta la probabilidad de generar tests nuevos dirigidos al mutante.

### Criterio de aceptación de la salida del LLM

La salida debe contener la palabra `assert` y el nombre de la función (`generate_test_oracle.py:97-119`); si sale vacía o sin `assert`, se reintenta recursivamente. El paper dice hasta 10 intentos; si se agotan, la tarea se marca "problemática" y queda fuera del denominador del MS reportado.

### Syntax Fixer, dos fases

1. **Re-prompt al LLM** con "Fix the syntax error the last line of the following code" y solo 20 tokens de respuesta, que se *appendea* al código existente (`generate_test_oracle.py:237-257`). La apuesta implícita: el error típico es una última línea truncada por el límite de tokens de la generación original.
2. **Si persiste**, se usa `ast.parse` para localizar la línea del error y se truncan recursivamente las líneas desde ahí (`generate_test_oracle.py:58-68`).

Según la Tabla 4 del paper, la fase 2 (truncado) arregla mucho más que la fase 1 (re-prompt): 60–84% vs 13–32% de los errores de sintaxis.

### Criterio de "muerto" vs "sobreviviente" (el corazón ejecutable del experimento)

En `Mutation_Score.py:97-126`: se escribe `mutante + tests + "test()"` a un archivo temporal y se ejecuta con `python3` y timeout de 10s:

- **exit code 0** → el mutante **sobrevive** (el test no lo detectó).
- **exit 1 con `AssertionError` en stderr** → el mutante **muere** (¡solo cuenta como "muerto" si el fallo fue específicamente una aserción!).
- **exit 1 con otro tipo de error** → se marca **problemático**, se excluye del denominador: `MS = killed / (all - problematic)` (línea 133).
- **timeout** → también problemático.

### Intended Behavior Repair, mecánica exacta

En `Sematic_err_correction.py:24-111`: corre cada assert individualmente contra el PUT; si lanza `AssertionError`, parte el assert por `==` (o `is`), ejecuta `print(lado_izquierdo)` contra el PUT, y reconstruye el assert con la salida real capturada por stdout. Limitaciones explícitas: parsing por strings (no AST), solo soporta aserciones de una línea de la forma `assert f(x) == y`, y los tipos se serializan como texto vía stdout. El paper (§5.4) reconoce que solo maneja aserciones "primitivas".

### MutPy como generador de diffs, no como framework

`Mutants_generation.py:40-52` corre `mut.py --target PUT --unit-test test -m` y guarda el **stdout** (un reporte de texto) en un `.txt`. Luego `Seperate_Mutants` (líneas 55-121) **parsea ese texto**: líneas que empiezan con `- [#...]` indican el tipo de operador; líneas que empiezan con `+` indican `número_de_línea: contenido_mutado`. Con esa información reconstruye cada mutante como archivo `.py` independiente, reemplazando esa línea en una copia del original.

Es decir: MuTAP no usa la API de MutPy directamente — la usa como *generador de diffs en texto* y reconstruye los mutantes a mano. Para una reimplementación en otro lenguaje esto es clave: no hace falta MutPy en sí, hace falta *cualquier herramienta* que produzca variantes de un archivo con un cambio de operador (ver Tabla 1 más abajo), materializadas como archivos independientes ejecutables.

### Minimización greedy

`greedy_test_generator.py:134-217`: extrae todos los asserts del test fusionado, puntúa cada uno por cuántos mutantes hace fallar, los ordena descendente, y va añadiendo un assert al conjunto final solo si el conteo total de mutantes fallados aumenta respecto al conjunto actual. No resuelve el problema NP-difícil de "mínimo conjunto que cubre todos los mutantes" (set cover) — es una heurística barata. Resultado del paper: baja de decenas de aserciones candidatas a **2.2–2.6 aserciones promedio por PUT**.

### Tabla de operadores de mutación usados (Tabla 1 del paper)

| Operador | Significado | Ejemplo original → mutante |
|---|---|---|
| AOD | Arithmetic Operator Deletion | `result.append(numbers[-1])` → `result.append(numbers[1])` |
| AOR | Arithmetic Operator Replacement | `return number % 1.0` → `return number * 1.0` |
| ASR | Assignment Operator Replacement | `current_depth += 1` → `current_depth -= 1` |
| BCR | Break/Continue Replacement | `if i % j != 0: break` → `if i % j != 0: continue` |
| COD | Conditional Operator Deletion | `if not string: return ''` → `if string: return ''` |
| COI | Conditional Operator Insertion | `if balance < 0: return True` → `if not balance < 0: return True` |
| EHD | Exception Handler Deletion | `except: pass` → `except: raise` |
| EXS | Exception Swallowing | `except: return False` → `except: pass` |
| LCR | Logical Connector Replacement | `if s[-1]=='y' or s[-1]=='Y':` → `if s[-1]=='y' and s[-1]=='Y':` |
| ROR | Relational Operator Replacement | `if c[n] <= 1:` → `if c[n] >= 1:` |
| SIR | Slice Index Remove | `l[::3] = sorted(l[::3])` → `l[:] = sorted(l[:])` |

MutPy aplica **un operador a la vez** para generar cada mutante (no combina varios cambios en un solo mutante).

### Hiperparámetros del experimento (§4.1)

- **Codex:** `code-davinci-002`, temperatura 0.8, máx. 250 tokens para generar tests / 20 tokens para fix de sintaxis, stop word `"` (zero-shot) o `</test>` (few-shot).
- **llama-2-chat:** temperatura 0.8 en el paper (aunque en los scripts del repo el default del CLI es 1.0, con seeds 42 o 1024 según el script). Prompt con roles `system`/`user`/`assistant`.
- **Reintentos:** hasta 10 corridas por prompt antes de marcar la tarea como "problemática".
- **Benchmarks:** HumanEval (164 PUTs, 1260 mutantes totales) y Refactory (1710 programas buggy reales de estudiantes, 5 enunciados de asignaciones de un curso de programación en Python).
- **Comparador (baseline):** Pynguin 0.17.0 con el algoritmo DynaMOSA, timeout de generación de 600s (default de la herramienta).

---

## 7. Estructura de directorios y datos

Convención de rutas que todos los scripts asumen implícitamente (deducida del código, no documentada explícitamente en el README):

```
HumanEval/Testing_HumanEval/<task_num>/
    script_NDS_<n>.py                    # el PUT
    Codex/                                # todas las salidas del LLM por etapa
        test_oracle_NDS_<n>.py            # salida cruda del prompt inicial
        T_O_FS_synxfixed_<n>.py           # tras syntax fix (few-shot)
        T_O_FS_semticfixed_<n>.py         # tras behavior repair  ← este es el IUT
        test_oracle_FS_Mut_<n>_<j>.py     # un AUT por mutante j
        T_O_FS_greedy.py                  # FUT tras minimización
    Mutants/
        mutants_all_<n>.txt               # salida cruda (texto) de MutPy
        mutant_<n>_<i>.py                 # cada mutante materializado como archivo
    Pynguin/                              # tests generados por el baseline
    llama/                                # variante de salidas con llama-2-chat

Refactory/Reference_Scripts/Tests/q<1..5>/   # estructura análoga para el 2° benchmark
    Wrong_st/<script>/wrong/                 # las variantes buggy reales de estudiantes
```

**Cada etapa se comunica con la siguiente solo por archivos y CSVs.** Ejemplo concreto: `Mutation_Score.py` escribe `lst_survived` como una lista Python serializada dentro de una celda de CSV; `augmented_prompt.py` la lee de vuelta con `ast.literal_eval` (`augmented_prompt.py:80`). No hay schema ni validación de ese contrato — es texto que "se sabe" que tiene ese formato.

**Datos ya generados incluidos en el repo:** `Data/Codex_test.jsonl.gz` y `Data/llama2_test.jsonl.gz` contienen los tests generados (antes y después de la augmentación) para todas las tareas evaluadas en el paper. `Read_json_data.py` los carga a un pickle para análisis posterior — útil si quieres reproducir las tablas de resultados sin volver a llamar al LLM.

---

## 8. Instrucciones de uso

### 8.1 Requisitos previos reales (más allá de requirements.txt)

```bash
pip install pandas openai        # lo que declara requirements.txt (desactualizado, ver §9)
pip install mutpy                # motor de mutación — NO está en requirements.txt pero es obligatorio
pip install pynguin               # solo si se quiere correr el baseline comparativo
pip install transformers torch fire   # solo si se usa la variante llama-2-chat (llama_util/)
```

Además se necesita una API key de OpenAI configurada (`openai.api_key`, actualmente hardcodeada como placeholder en `generate_test_oracle.py:8`) o, si se sigue el camino llama-2-chat, acceso a los pesos del modelo vía HuggingFace (`access_token` en `chat_completion_inital.py:36`).

### 8.2 Secuencia completa de comandos (pipeline con Codex, ejemplo real del README)

Para una tarea del dataset HumanEval (aquí, tarea 92, `any_int`):

```bash
# 1. Prompt inicial (few-shot) + fix de sintaxis
python generate_test_oracle.py "fewshot" "HumanEval" 92 "script_NDS_" "T_O_FS_synxfixed_" "fewshot_synx_fix.csv"

# 2. Reparación del comportamiento esperado de las aserciones (Intended Behavior Repair)
python semantic_err_correction.py "HumanEval" 92 "T_O_FS_synxfixed_" "T_O_FS_semticfixed_" "fewshot_semantic_fix.csv"

# 3. Generación de mutantes con MutPy
python Mutants_generation.py "HumanEval" 92 "script_NDS_" "mutant_type.csv"

# 4. Cálculo del Mutation Score y detección de mutantes sobrevivientes
python Mutation_Score.py "HumanEval" 92 "T_O_FS_semticfixed_" "fewshot_mutant_score.csv"

# 5. Aumentar el prompt con cada mutante sobreviviente y re-generar tests
python augmented_prompt.py "fewshot" "HumanEval" 92 "T_O_FS_semticfixed_" "test_oracle_FS_Mut_" "fewshot_mutant_score.csv"

# 6. Fusionar IUT + todos los AUT generados
python Merge_all_mut.py "HumanEval" 92 "T_O_FS_semticfixed_" "test_oracle_FS_Mut_" "T_O_FS_Mut_all_"

# 7. Minimización greedy de aserciones (se corre sobre TODO el dataset, no por tarea)
python greedy_test_generator.py "HumanEval" "greedy_FS_results.csv"
```

**Importante:** el paso 7 (`greedy_test_generator.py`) no toma un `task_num` — recorre todas las carpetas de tareas del dataset de una vez (ver `directory_crawler` en el propio script), así que normalmente se corre al final, una sola vez, después de haber procesado todas las tareas que se quieran incluir.

### 8.3 Significado de los argumentos posicionales (comunes a varios scripts)

| Argumento | Valores válidos | Notas |
|---|---|---|
| `[prompt type]` | `"normal"` (zero-shot) o `"fewshot"` | inconsistencia real en el repo: `generate_test_oracle.py` espera `"fewshot"`/cualquier-otra-cosa, pero `augmented_prompt.py` compara explícitamente contra `"normal"` — usar literalmente esos strings, no sinónimos |
| `[dataset]` | `"HumanEval"` o `"Refactory"` | determina qué convención de rutas se usa internamente |
| `[task_num]` | `1–163` para HumanEval, `1–5` para Refactory | Refactory antepone `"q"` automáticamente (`q1`...`q5`) dentro del código, no hace falta pasarlo así |
| `[script name]` / `[input prefix name]` | prefijo de archivo, p. ej. `"script_NDS_"` | debe coincidir exactamente con el prefijo real del archivo en disco |
| `[output prefix name]` | prefijo elegido para la salida | libre, pero conviene seguir la convención `T_O_..._` usada en los ejemplos |
| `[csv report filename]` | debe terminar en `.csv` | todos los scripts validan la extensión y abortan si no la tiene |

### 8.4 Para correr con llama-2-chat en vez de Codex

No hay un único comando equivalente al de arriba — la variante llama-2 vive en `llama_util/` y requiere GPU (los scripts fuerzan `.to("cuda:0")`, sin fallback a CPU):

```bash
python chat_completion_inital.py --model_name <ruta_o_hf_id_de_llama-2-chat>   # genera tests iniciales
python chat_completion_mutant.py --model_name <ruta_o_hf_id_de_llama-2-chat>   # augmentation con mutantes
```

**Advertencia:** `chat_completion_inital.py` importa `llama_prompt_generator`, un módulo que **no está presente en el repo** (ver §9). Sin reconstruirlo, esta variante no ejecuta.

### 8.5 Para correr el baseline Pynguin (comparación)

```bash
python utils/pynguin_test_generator.py     # genera tests con Pynguin sobre HumanEval
python utils/pynguin_test_executor.py      # ejecuta esos tests contra los mutantes ya generados
python utils/pynguin_test_mutant.py        # variante centrada en cálculo de MS para Pynguin
```

Estos asumen que los mutantes (paso 3 del pipeline principal) ya fueron generados previamente, porque reutiliza la misma carpeta `Mutants/`.

### 8.6 Inspeccionar resultados ya generados (sin llamar a ningún LLM)

Si solo se quiere estudiar el formato de las salidas o reproducir las tablas del paper sin gastar cuota de API:

```bash
python Read_json_data.py     # vuelca Data/Codex_test.jsonl.gz y Data/llama2_test.jsonl.gz a un pickle
```

También se puede inspeccionar directamente `HumanEval/Testing_HumanEval/92/` en este repo local, que ya contiene un ejemplo completo materializado en disco (PUT, mutantes, tests en cada etapa, y el FUT final `T_O_NDS_mut_all_greedy.py`).

---

## 9. Bugs y advertencias — el repo no corre tal cual

Esto ahorra días de depuración. Es un *replication package* académico razonable, pero el código que produjo los resultados del paper era, en varios puntos, distinto al publicado:

1. **API de OpenAI muerta e incompatible con el propio requirements.txt.** `generate_test_oracle.py` usa `openai.Completion.create(...)` (API pre-1.0), pero `requirements.txt` fija `openai==1.51.2`, versión donde esa llamada ya no existe. Codex (`code-davinci-002`) además fue retirado por OpenAI en 2023 — no hay forma de llamar a ese modelo exacto hoy. **Fix necesario:** reescribir `call_prompt_on_model` con el SDK moderno (`client.chat.completions.create` o `client.completions.create` según el modelo elegido) y sustituir el modelo por uno de chat vigente.

2. **pandas incompatible.** `Mutation_Score.py:137` usa `result_dt.append(...)`, método eliminado en pandas 2.x, pero `requirements.txt` fija `pandas==2.2.3`. **Fix:** sustituir por `pd.concat([result_dt, pd.DataFrame([...])], ignore_index=True)`.

3. **Módulo faltante.** `llama_util/chat_completion_inital.py:12` y `chat_completion_mutant.py:12` importan `llama_prompt_generator` (funciones `prompt_generator`, `save_raw_output`, `add_mutant_to_prompt`, `return_list_of_mut_task`), que **no existe en ningún archivo del repo**. Hay que reconstruirlo inferiendo su comportamiento de cómo se usa en esos dos scripts y de los helpers análogos en `generate_test_oracle.py`/`augmented_prompt.py`.

4. **Bug de indentación que desactiva la generación de mutantes para HumanEval.** En `Mutants_generation.py`, el bloque que realmente invoca `mut.py` (líneas ~37-51) está anidado **dentro** del `if DATASET == "Refactory":`, por lo que la rama `if DATASET == "HumanEval":` (líneas 6-19) solo arma las rutas pero nunca ejecuta la mutación. Para usar el pipeline con HumanEval hay que desindentar ese bloque fuera del `if Refactory` (o duplicarlo).

5. **Bugs de truthiness de Python (semánticamente rompen la lógica, no crashean):**
   - `Sematic_err_correction.py:76`: `elif item == 1 or 2:` se evalúa siempre como verdadero (porque `2` es truthy independientemente de `item`), así que también intenta "reparar" casos que deberían tratarse distinto (errores de tipo, timeouts) en vez de solo `AssertionError`.
   - `greedy_test_generator.py:24`: `if "Codex" and "Mutants" in dirs:` en Python evalúa `"Codex"` (string no vacío, siempre truthy) `and` `("Mutants" in dirs)` — es decir, la condición real es solo `"Mutants" in dirs`, no la intersección de ambas carpetas como probablemente se pretendía.

6. **Defaults del código que no coinciden con lo reportado en el paper.** `generate_test_oracle.py:288` llama a `check_test_oracle_synx(function_to_correct, 3)` → **3 reintentos** de syntax fix, mientras el paper (§4.1.1) dice hasta **10**. El modelo por defecto en la firma de `call_prompt_on_model` es `code-cushman-001` (`generate_test_oracle.py:76`), no `code-davinci-002` como se reporta en §4.1.3 — hay que pasarlo explícitamente al llamar la función si se quiere reproducir el paper exacto.

7. **Residuos de una iteración anterior del proyecto con GitHub Copilot** en vez de Codex/llama-2: nombres de archivo como `test_..._cp_few_shot.py` y una carpeta `"Copilot"` referenciada en `Mutants_generation.py:17-19`. No afecta la lógica actual, pero puede confundir al leer rutas.

8. **Rutas hardcodeadas a un solo dataset dentro de una función genérica.** `greedy_test_generator.py:210-211` escribe siempre a una ruta de `Refactory`, incluso cuando la función se está usando para HumanEval — es decir, el reporte de resultados del greedy para HumanEval probablemente se pisa o se escribe en el lugar equivocado si no se corrige.

**Conclusión práctica:** los datos ya generados en `Data/*.jsonl.gz` y en `HumanEval/Testing_HumanEval/92/` son la fuente de verdad de "cómo se veía la salida real"; el código es la referencia de "cómo se construyeron los prompts y se tomaron las decisiones", pero necesita parches puntuales (items 1-4 son bloqueantes; 5-8 son correcciones de fidelidad) antes de poder ejecutarse de punta a punta hoy.

---

## 10. Patrones y decisiones de diseño

### Patrones identificables

| Patrón | Dónde | Comentario |
|---|---|---|
| Pipes & Filters (por archivos) | todo el pipeline | cada script = filtro; los archivos en disco = pipes |
| Prompt templating con f-strings | `*PromptGenerator()` en cada script | prompts que terminan a medias (`assert `) para forzar completado |
| Subprocess sandboxing | `Mutation_Score.py:98`, `Sematic_err_correction.py:40` | ejecutar código no confiable en proceso aparte con timeout de 10s |
| Retry con degradación de criterio | `generate_test_oracle.py:97-119` | reintentos recursivos si la salida viene vacía o sin `assert` |
| Oráculo de regresión | `Sematic_err_correction.py` | el PUT se trata como la especificación de verdad |

### Por qué el autor eligió ciertas cosas

- **Completado en vez de chat (para Codex):** el prompt termina en `def test():\n    assert `. En 2023 Codex era un modelo de *completado*, no de chat; dejar la línea a medias fuerza al modelo a seguir escribiendo aserciones en vez de generar texto conversacional. Con modelos de chat modernos este patrón es innecesario y puede ser contraproducente.
- **Archivos en vez de base de datos:** es un experimento reproducible y auditable a mano, no un servicio en producción. Los datos quedan versionables, inspeccionables, y cada etapa es re-ejecutable de forma aislada.
- **MutPy como generador de diffs en texto, no como librería:** posiblemente porque necesitaban cada mutante materializado como archivo `.py` independiente y ejecutable en aislamiento (para el sandboxing por subprocess), y la salida `-m` de MutPy (mostrar mutantes en texto) era el camino más corto para conseguir eso sin integrarse a la API interna de la herramienta.

### Fortalezas arquitectónicas

- Re-ejecutabilidad por etapa: se puede depurar el paso 4 sin regenerar tests desde cero.
- LLM desacoplado del resto del pipeline: cambiarlo es cambiar `call_LLMs`.
- Sandboxing correcto y consistente: todo el código generado (tests, mutantes) corre en `subprocess` con timeout, nunca con `exec()` en el proceso principal.

### Debilidades / deuda técnica

- Acoplamiento por strings de rutas: un cambio de convención de nombres rompe silenciosamente etapas posteriores.
- Ausencia del orquestador central (el bucle del Algoritmo 1 no está codificado).
- Bugs reales listados en la §9.
- Parsing de aserciones por `.split('==')` en vez de AST: frágil ante aserciones multilínea, con `==` dentro de strings, o con múltiples operadores de comparación.
- `requirements.txt` no refleja las dependencias reales del proyecto.

---

## 11. Guía de migración a otro lenguaje

### 11.1 Qué NO conviene portar literalmente

El código en sí no es la unidad de reutilización correcta. Contiene bugs (§9), dependencias muertas (Codex ya no existe, `openai.Completion` fue eliminado del SDK), y le falta la pieza más importante (el orquestador). "Traducir línea por línea" significaría portar esos problemas a un segundo lenguaje. **La recomendación es reimplementar el paper (Algoritmos 1-6), usando el código solo como referencia de detalles finos.**

### 11.2 Componentes que se migran fácilmente (lógica pura, sin dependencias de Python)

Estos son ~200-300 líneas de lógica esencial, independientes del lenguaje, y son la parte que realmente vale la pena portar tal cual (como especificación, no como código):

| Componente | Por qué es fácil de portar | Equivalente necesario en el lenguaje destino |
|---|---|---|
| **Plantillas de prompt** (`*PromptGenerator`) | son texto con interpolación de variables, cero lógica de lenguaje | cualquier mecanismo de f-string/template del lenguaje destino |
| **Criterio de "muerto/sobreviviente"** (`Mutation_Score.py:97-126`) | es lógica de negocio pura: exit code + presencia de un string de error en stderr + timeout | ejecutar el binario/intérprete del lenguaje destino como subproceso, mismo criterio de 3 vías |
| **Algoritmo greedy de minimización** (`greedy_test_generator.py:134-217`) | es un algoritmo genérico sobre listas y conteos, no usa nada Python-específico | trivial en cualquier lenguaje con estructuras de datos básicas |
| **Tabla de operadores de mutación** (Tabla 1) | es una lista de transformaciones sintácticas conceptuales | hay que reimplementarlas para la gramática del lenguaje destino, pero el *catálogo* de qué mutar es reutilizable tal cual |
| **El bucle orquestador (Algoritmo 1)** | no existe aún en ningún lenguaje — es pseudocódigo puro en el paper | se escribe desde cero, sin deuda que arrastrar |
| **Formato de comunicación entre etapas** (archivos + CSV con listas serializadas) | es solo una convención de I/O | se puede simplificar a JSON/JSONL en la reimplementación, más portable que `literal_eval` de Python |

### 11.3 Componentes que requieren una pieza equivalente específica del lenguaje destino

| Componente Python original | Qué hace | Qué se necesita en el lenguaje destino |
|---|---|---|
| `ast.parse()` (`generate_test_oracle.py:50-68`) | valida sintaxis y localiza la línea del error | el parser/compilador del lenguaje destino en modo "solo verificar sintaxis", o una librería de parsing que exponga número de línea del error |
| `subprocess.run(["python3", ...], timeout=10)` | ejecuta el test/mutante aislado y captura exit code + stderr | ejecutar el intérprete/binario del lenguaje destino de la misma forma; el patrón (proceso aparte + timeout + inspección de exit code y stderr) es universal |
| MutPy (`mut.py -m`) | generador de mutantes con operadores predefinidos | buscar un motor de mutación maduro para el lenguaje destino (ver §11.4) — **esta es la pieza que define la viabilidad real de la migración** |
| Cliente OpenAI / HuggingFace `transformers` | llamar al LLM | cualquier SDK de LLM del lenguaje destino, o incluso llamar a una API HTTP genérica — es la parte más fácil de resolver en cualquier stack |
| `pandas` para CSVs con columnas tipo `lst_survived` | almacenar métricas intermedias | cualquier librería de manejo de tablas/CSV del lenguaje destino, o mejor aún, JSON estructurado en vez de listas serializadas dentro de celdas CSV |

### 11.4 La pregunta que define la viabilidad de la migración

**¿Existe un motor de mutación maduro para el lenguaje destino?** Esta es la pieza insustituible del experimento (MutPy en el caso de Python). Ejemplos conocidos en otros ecosistemas: PIT (Java), Stryker (JavaScript/TypeScript/C#), mutmut (alternativa a MutPy en Python), cargo-mutants (Rust). Si el lenguaje destino tiene una herramienta equivalente que exponga (a) lista de operadores aplicables, y (b) capacidad de materializar cada mutante como archivo independiente ejecutable, la migración es directa. Si no existe, ese es el verdadero cuello de botella del proyecto — no el LLM, no el pipeline de orquestación.

### 11.5 Checklist mínimo para una reimplementación funcional (independiente del lenguaje)

1. Cliente LLM con soporte de prompt de sistema/usuario/asistente (trivial hoy con cualquier modelo de chat).
2. Validador de sintaxis del lenguaje destino que devuelva número de línea del error.
3. Ejecutor sandboxeado (subprocess + timeout) que distinga tres resultados: pasa / falla-por-aserción / falla-por-otro-error.
4. Motor de mutación con operadores aritméticos/relacionales/lógicos/condicionales equivalentes a la Tabla 1, capaz de emitir cada mutante como programa compilable independiente.
5. El orquestador (Algoritmo 1): refinar → medir MS → mientras `MS < 100%` y queden mutantes sin usar, aumentar el prompt con UN mutante sobreviviente y volver a refinar/medir → minimizar con greedy al final.
6. Métricas de comparación con el paper: MS promedio, % de PUTs con MS=100%, número de tests tras minimización, y (si hay un benchmark de bugs reales disponible) tasa de detección de código con fallos reales.

---

## 12. Resultados del paper (referencia rápida)

**HumanEval — Tabla 2 del paper** (código sintético, PUTs correctos):

| Prompt | Modelo | Método | MS (%) | PUTs con MS=100% |
|---|---|---|---|---|
| — | — | Pynguin | 65.94% | 28.22% (46/164) |
| Zero-shot | Codex | MuTAP | 89.13% | 41.72% (68) |
| Zero-shot | llama-2-chat | MuTAP | 91.98% | 68.09% (111) |
| Few-shot | Codex | MuTAP | 92.02% | 49.69% (81) |
| Few-shot | llama-2-chat | **MuTAP** | **93.57%** | **69.93% (114)** |

**Refactory — Tabla 3 del paper** (código real con bugs de estudiantes, sobre 1710 muestras):

| Prompt | Modelo | Método | Bugs detectados |
|---|---|---|---|
| — | — | Pynguin | 67.54% (1155) |
| Zero-shot | Codex | MuTAP | 84.03% (1437) |
| Zero-shot | llama-2-chat | MuTAP | 93.22% (1594) |
| Few-shot | Codex | MuTAP | 89.41% (1529) |
| Few-shot | llama-2-chat | **MuTAP** | **94.91% (1623)** |

**Hallazgos textuales del paper (Findings 1-3):**

- MuTAP genera tests más efectivos que Pynguin y que el LLM sin refinamiento/augmentación (zero-shot/few-shot puro), sin necesitar muchos más tests tras la minimización.
- Los pasos de Syntax Fixing e Intended Behavior Repair arreglan hasta 95.94% y 89.86% de errores sintácticos y funcionales respectivamente. Solo hasta un 27% de mutantes sobrevivientes no contribuyen a mejorar el MS cuando se usan para aumentar el prompt.
- MuTAP iguala o supera a Pynguin y al baseline en todos los tipos de mutantes evaluados; usar un LLM con formato de diálogo (llama-2-chat) mejora el rendimiento frente a completado plano (Codex).

---

## 13. Preguntas abiertas / próximos pasos

Pendientes que quedaron identificados durante el análisis, útiles para retomar en una próxima sesión:

- [ ] Decidir si la reimplementación se hace en el mismo Python (corrigiendo bugs + añadiendo el orquestador) o directamente en el lenguaje destino final.
- [ ] Investigar si existe un motor de mutación maduro para el lenguaje destino elegido (§11.4) — esto condiciona todo lo demás.
- [ ] Explorar si vale la pena mejorar el **Intended Behavior Repair** (parsing por AST en vez de `.split('==')`, soporte de aserciones multilínea) como aporte original de la investigación de oráculos.
- [ ] Revisar `additional_results.xlsx` (no explorado en este análisis) — podría contener desagregados útiles para comparar contra una reimplementación.
- [ ] Reconstruir el módulo faltante `llama_prompt_generator` solo si se decide usar la variante de chat como referencia, o descartarla completamente en favor de un cliente LLM moderno unificado.

---

*Informe generado a partir del análisis del código fuente (`MuTAP/`, `llama_util/`, `utils/`, `HumanEval/`) y del paper `grupo_1_2308.16557v1.pdf` (16 páginas). Referencias de línea verificadas contra el estado del repo al 2026-07-13.*
