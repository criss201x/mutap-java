# Informe de Análisis: ChatTester — Arquitectura, Mecánica y Guía de Replicación

> **Documento de estudio personal.** Basado en el análisis del repositorio [FudanSELab/ChatTester](https://github.com/FudanSELab/ChatTester) y el paper *"No More Manual Tests? Evaluating and Improving ChatGPT for Unit Test Generation"* (arXiv:2305.04207v3, Yuan et al., FSE 2024). Objetivo: entender la mecánica completa del experimento para replicarlo/extenderlo en una investigación propia sobre oráculos de prueba.
>
> Fecha de análisis: 2026-07-13.

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Mapa repositorio ↔ paper](#2-mapa-repositorio--paper)
3. [Arquitectura en profundidad](#3-arquitectura-en-profundidad)
4. [Patrones y decisiones de diseño](#4-patrones-y-decisiones-de-diseño)
5. [Flujo paso a paso (traza real)](#5-flujo-paso-a-paso-traza-real)
6. [Conceptos clave explicados](#6-conceptos-clave-explicados)
7. [Hallazgo clave para investigación de oráculos](#7-hallazgo-clave-para-investigación-de-oráculos)
8. [Preguntas y respuestas](#8-preguntas-y-respuestas)
9. [Guía de instalación y ejecución](#9-guía-de-instalación-y-ejecución)
10. [Guía de replicación con datos propios](#10-guía-de-replicación-con-datos-propios)
11. [Guía de migración a un LLM moderno](#11-guía-de-migración-a-un-llm-moderno)
12. [Troubleshooting](#12-troubleshooting)
13. [Checklist de replicación](#13-checklist-de-replicación)
14. [Resumen, debilidades y next steps](#14-resumen-debilidades-y-next-steps)

---

## 1. Resumen ejecutivo

ChatTester responde a una observación empírica incómoda: cuando le pides a ChatGPT "escríbeme un test unitario para este método Java", el resultado *parece* correcto (≈100% sintácticamente válido) pero **solo el 24.8% pasa la ejecución real**. El resto falla al compilar (usa símbolos inexistentes, accede a miembros privados) o falla en la aserción (oráculo incorrecto — 85.5% de los fallos de ejecución).

ChatTester no reentrena el modelo: lo envuelve en un **lazo de retroalimentación con el compilador y el test runner reales**. Dos ideas centrales:

1. **Initial Test Generator** — antes de generar el test, se le pide al LLM que explique en una frase la **intención** del método bajo prueba. Esto mejora la calidad de las aserciones (el oráculo).
2. **Iterative Test Refiner** — el test generado se compila/ejecuta de verdad contra el proyecto Maven real; si falla, se extrae el mensaje de error, se localiza la clase involucrada, se le da al LLM su API pública, y se le pide reparar solo la línea marcada. Se repite hasta que compile/pase o se agote un presupuesto de iteraciones.

**Resultado (Tabla 7 del paper):** compilación exitosa 39.0% → 73.3% (+34.3 puntos); ejecución exitosa 22.3% → 41.0% (+18.7 puntos), usando `gpt-3.5-turbo`. La técnica generaliza a CodeLlama-Instruct-34B y CodeFuse-34B.

**Idea que te llevas:** *el compilador y el test runner son un oráculo gratuito y perfecto; ChatTester convierte sus mensajes de error en prompts.*

---

## 2. Mapa repositorio ↔ paper

| Directorio / archivo | Rol en el experimento | Componente del paper |
|---|---|---|
| [`RepoData/`](../ChatTester/RepoData/) | Dataset: pares (método focal, test) en JSON por proyecto, con contexto pre-extraído | Benchmark §3.1 (1,000 pares de 185 proyectos) |
| [`Repos/`](../ChatTester/Repos/) | Proyectos Maven reales donde se compilan/ejecutan los tests generados | "Validation environment" |
| [`ExperimentCode/InitialPhrase_Experiment.py`](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py) | Genera el primer test (con o sin intención) | Initial Test Generator §5.1 |
| [`ExperimentCode/ChatGptTester.py`](../ChatTester/ExperimentCode/ChatGptTester.py) | Bucle iterativo de reparación de errores de compilación/ejecución | Iterative Test Refiner §5.2 |
| [`ExperimentCode/Deal/Compile_Test_INFO.py`](../ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py) | Parsea logs de Maven y XMLs de Surefire | EM Parser (Error Message Parser) |
| [`ExperimentCode/Deal/FeedbackPrompt.py`](../ChatTester/ExperimentCode/Deal/FeedbackPrompt.py) | Construye los prompts de reparación (compilación y aserción) | Iterative Prompt Constructor |
| [`Java_Analyzer/src/main/java/PublicInfo_collection.java`](../ChatTester/Java_Analyzer/src/main/java/PublicInfo_collection.java) | Extrae con JavaParser la API pública de una clase concreta | Code Analyzer |
| [`Java_Analyzer/src/main/java/ExtractClassFromOverride.java`](../ChatTester/Java_Analyzer/src/main/java/ExtractClassFromOverride.java) | Resuelve de qué clase viene un método sobrescrito mal | Code Analyzer (caso especial) |
| [`ExperimentCode/ProcesFinalResult.py`](../ChatTester/ExperimentCode/ProcesFinalResult.py) | Post-proceso final; incluye reparación de aserciones huérfanas | No descrito explícitamente en el paper (ver §7) |
| [`CoverageCal/`](../ChatTester/CoverageCal/) | Inyecta los tests generados en los repos y corre JaCoCo | Métricas de cobertura RQ2/RQ7 |
| `ExperimentCode/Contain_intention/`, `No_intention/`, `Iterate/`, `IterateResultDeal/` | Carpetas de salida (tests generados, logs, resultados JSON) | — |

---

## 3. Arquitectura en profundidad

### 3.1 Diagrama de flujo de datos

```
RepoData/*.json  (pares método+test, contexto ya extraído)
        │
        ▼
┌──────────────── FASE 1: Initial Test Generator ─────────────────┐
│  InitialPhrase_Experiment.py                                     │
│                                                                  │
│   método focal ─▶ [LLM #1: "¿cuál es la intención?"] ─▶ intención│
│                                    │                             │
│   intención + contexto ─▶ [LLM #2: "escribe el test"] ─▶ test    │
│                                    │                             │
│   test ─▶ se inyecta en TestCodeShell ─▶ Repos/<proj>/src/test/  │
│                                    │                             │
│                 mvn test-compile  &&  mvn test                   │
│                                    │                             │
│                        {Compile: 0/1, Test: 0/1}                 │
└────────────────────────────────────┬─────────────────────────────┘
                                      ▼
                              result_1.json
                                      │
┌──────────────── FASE 2: Iterative Test Refiner ────────────────┐
│  ChatGptTester.py :: IteratePred()                              │
│                                                                 │
│   ¿ya compila y pasa? ──SÍ──▶ final_result.json  (fin)          │
│         │ NO                                                    │
│         ▼                                                       │
│   [EM Parser]  Compile_Test_INFO.py                             │
│      log de Maven ─▶ {ERROR_MESSAGE, ERROR_LINE, Class_Name}    │
│         │                                                       │
│         ▼  (si el error apunta a una clase concreta)             │
│   [Code Analyzer]  PublicInfo_collection.java (JavaParser)      │
│      Clase.java ─▶ package + campos y firmas PÚBLICAS           │
│         │                                                       │
│         ▼                                                       │
│   [Prompt Constructor]  FeedbackPrompt.py                       │
│      test con  <Buggy Line>: msg  +  info de la clase           │
│         │                                                       │
│         ▼                                                       │
│   [LLM #3: "repara la línea buggy"] ─▶ test nuevo ─▶ recompila  │
│         │                                                       │
│   [Controller]  ¿bajó el nº de errores? ¿límite alcanzado?      │
│      · sí baja  → sigue parcheando                               │
│      · no baja  → REGENERA desde cero (con intención)            │
│      · compila pero falla test → modo testRepair (oráculo)       │
│      · iter>3 ó IterTest>5 ó TotalIter>30 → se rinde              │
└────────────────────────────────────┬─────────────────────────────┘
                                      ▼
                              final_result.json
                                      │
                                      ▼
              ProcesFinalResult.py  (limpieza + relleno de aserción)
                                      │
                                      ▼
              CoverageCal/ (Mergy.py + jacoco.py) ─▶ cobertura %
```

### 3.2 Componentes principales y su rol

| Caja en la Figura 7 del paper | Clase / función en el código | Qué hace en concreto |
|---|---|---|
| **Intention Prompt** | `Unit.intention_unit()` | 1 llamada al LLM: "describe la intención en una frase" |
| **Generation Prompt** | `ChatGptTester_inital.Contain_intention()` | 2ª llamada: genera el test usando la intención |
| **Validator (Compiler)** | `adhoc_excute()` / `Compile_Test_sub_unit()` | corre `mvn test-compile` y `mvn test` |
| **EM Parser** | `Compile_Test_INFO.CompileInfo` / `TestINFO` | extrae `{error, línea, clase}` del log y del XML de Surefire |
| **Code Analyzer** | `Java_Analyzer/…/PublicInfo_collection.java` | extrae la API pública de la clase culpable |
| **Iterative Prompt Constructor** | `FeedbackPrompt.CompilePrompt` / `TestPrompt` | arma el prompt de reparación |
| **Controller** | bucle `while True` en `IteratePred()` | decide continuar / regenerar / rendirse |

### 3.3 Cómo se conectan los módulos

- **Patrón de una sola puerta al LLM.** Toda interacción con el modelo pasa por la clase `Unit` (métodos `intention_unit`, `method_pred_unit`, `generate`). Es el punto único de inyección para cambiar de modelo o proveedor.
- **Comunicación entre fases por ficheros JSON, no por memoria.** La Fase 1 escribe `result_1.json`; la Fase 2 lo lee. Esto permite ejecutar las fases por separado y en momentos distintos (ver §9).
- **La "base de datos" es el sistema de ficheros + git.** No hay BD. El estado vive en (a) los JSON de `RepoData`, (b) el repositorio git de cada proyecto en `Repos/` usado como sandbox transaccional, y (c) los JSON de salida.

---

## 4. Patrones y decisiones de diseño

### 4.1 Patrones identificables

1. **Generate-and-validate / self-repair loop.** El patrón arquitectónico central: generar → ejecutar → observar error → corregir. Es la razón de ser del proyecto.
2. **Facade sobre el LLM** (`Unit`). Un único punto de contacto con el modelo, independiente de si es ChatGPT o un modelo local (CodeLlama/CodeFuse).
3. **Pipeline por artefactos en disco.** Cada fase produce ficheros que la siguiente consume; facilita depurar y reanudar.
4. **Sandbox transaccional con git.** Antes de tocar un proyecto: `git add . && git commit -m "Initial commit for safety"`; en el `finally`: `git restore . && git clean -fd` ([InitialPhrase_Experiment.py:104-134](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L104-L134)). Cada test se evalúa sobre un estado limpio.

### 4.2 Por qué X en vez de Y (decisiones del autor)

- **¿Por qué compilar el proyecto entero en vez del test aislado?** Porque el objetivo es *realismo*: los errores "no encuentro el símbolo X" solo aparecen si el test se resuelve contra el classpath real. El precio es caro (~30s por iteración recompilando todo); el propio paper lo señala como mejora pendiente (compilación incremental).
- **¿Por qué separar "intención" de "generación" en dos llamadas?** El 85.5% de los fallos de ejecución son aserciones incorrectas por falta de comprensión del método. Verbalizar la intención primero es *chain-of-thought* aplicado a oráculos.
- **¿Por qué ocultar al LLM el `expected vs actual` del `AssertionError`?** En [Compile_Test_INFO.py:353](../ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L353): si el error es de aserción, solo se pasa el *tipo* (`java.lang.AssertionError`), nunca los valores. Si se le diera el valor "actual", el LLM lo copiaría y crearía un **oráculo tautológico** (`assertEquals(3, foo())` cuando `foo()` devuelve 3, sin importar si es correcto). Ocultarlo lo obliga a razonar sobre la intención.

### 4.3 Fortalezas

- El lazo de validación es real (no simulado).
- Punto único de contacto con el LLM (`Unit`) → fácil de sustituir el modelo.
- Sandbox git → reproducibilidad entre corridas.
- Cada prompt de reparación se guarda en `RepairProcess/*.txt` → trazabilidad total, muy útil para depurar tu propia réplica.

### 4.4 Debilidades / deuda técnica

- **Parsing 100% textual/regex.** Extrae código por bloques ` ``` `, recorta el método contando llaves (`return_code`), detecta éxito con `grep "BUILD SUCCESS"`, cuenta errores con `re.search(r'\d+ error')`. Frágil ante cualquier variación de formato de salida del LLM o del compilador.
- **Dependencia del idioma inglés.** El parser busca literales en inglés; por eso se fuerza `JAVA_TOOL_OPTIONS='-Duser.language=en -Duser.country=US'`. Con locale en español, el pipeline **falla silenciosamente**: compila, no reconoce el error, y asume que todo salió bien.
- **`os.chdir()` global** para entrar/salir de proyectos: no es thread-safe, imposible paralelizar sin refactor.
- **Rutas y claves hardcodeadas**: JDK de macOS (`/Library/Java/JavaVirtualMachines/...`), proxy `openkey.cloud`, API de OpenAI v0.x (`openai.ChatCompletion`, deprecada desde 2023).
- **Discrepancia paper↔código en los límites de iteración.** El paper dice "máx. 3 refinamientos inválidos"; el código real usa `iter > 3 or IterTest > 5 or TotalIter > 30` ([ChatGptTester.py:306](../ChatTester/ExperimentCode/ChatGptTester.py#L306)).
- **`CoverageCal/scripts/jacoco.py` es código de investigación, no productizado**: mezcla funciones activas con bloques comentados (`run_combine`, `generate_test_folder`, `move_and_test`, etc.), típico de un script usado ad-hoc durante los experimentos del paper. Al replicar, hay que leer con cuidado cuál función es la que realmente se ejecutó para cada tabla del paper.

---

## 5. Flujo paso a paso (traza real)

Ejemplo real extraído de tu repo: el método `toString()` de la clase interna `AttributeInfo`, proyecto Zappos. Traza completa guardada en [`ExperimentCode/Iterate/Zappos_zappos-json/RepairProcess/JsonReaderCodeGenerator_ESTest.java_toString()_prompt.txt`](../ChatTester/ExperimentCode/Iterate/Zappos_zappos-json/RepairProcess/JsonReaderCodeGenerator_ESTest.java_toString\(\)_prompt.txt). Cada bloque empieza con `TotalIter-->IterCompile-->iter-->repairTag`.

**Paso 0 — Fase 1.** `InitialPhrase_Experiment.py` pide la intención y genera el test inicial; se inyecta en el `TestCodeShell` (esqueleto EvoSuite con package/imports) y se compila. **No compila** → se registra en `result_1.json` con `Compile:0`.

**Paso 1 — Arranca el refiner** (bloque `0-->1-->0`, `repairTag=compileRepair`). El EM Parser extrajo:
```
no suitable constructor found for JsonBeanAttribute(java.lang.String,java.lang.String)
```
El Prompt Constructor arma:
```
# Test Method
    @Test
    public void testToString() {
        Class<?> attrType = String.class;
           <Buggy Line>: no suitable constructor found for JsonBeanAttribute(java.lang.String,java.lang.String)
        JsonBeanAttribute detail = new JsonBeanAttribute("exampleDetail", "exampleType");
        ...
# Instruction
The test method has a bug error (marked <Buggy Line>).
Please repair the buggy code line and return the complete and compilable test method after repair.
```

**Paso 2 — El LLM responde**, se recompila. Nuevo error (bloque `1-->2-->0`):
```
<Buggy Line>: incompatible types: java.lang.String cannot be converted to java.lang.reflect.Method
JsonBeanAttribute detail = new JsonBeanAttribute("exampleDetail", "exampleType", null);
```
El LLM intentó añadir un tercer argumento `null` pero se equivocó de tipo.

**Paso 3 — El Controller detecta estancamiento y ESCALA.** Cuando el número de errores deja de bajar (`error_numbers[-1] >= error_numbers[-2]`, [ChatGptTester.py:276](../ChatTester/ExperimentCode/ChatGptTester.py#L276)), se activa `re_generate_Tag`. El prompt cambia radicalmente (bloque `2-->3-->1`): abandona el parcheo línea a línea y **regenera desde cero** con el método focal completo + intención:
```
# Focal Method
static class AttributeInfo {
  private Class<?> attrType; private JsonBeanAttribute detail;
  public AttributeInfo(Class<?> attrType, JsonBeanAttribute detail) {...}
  @Override public String toString() {
      return attrType.getSimpleName() + "#" + detail.toString() + "->" + detail.getJsonKey();
  }
}
# Method Intention
The overall intention of the toString() method ... is to generate a string representation
that combines the simple name of the attribute type, the string representation of the
JsonBeanAttribute detail, and the JSON key ...
# Instruction
Please generate a complete and compilable test method for the `Focal Method` based on
the `Method Intention` and Class Information.
```

**Transformación de datos en cada paso:** `método focal (texto)` → `intención (NL)` → `test (código)` → `error de Maven (log)` → `{error, línea, clase} (dict)` → `prompt marcado con <Buggy Line> (texto)` → `test nuevo (código)` → … hasta `{Compile:1, Test:1}`.

**Paso final.** Al compilar y pasar, se registra en `final_result.json` con el número total de iteraciones. `ProcesFinalResult.py` limpia y, si queda una aserción sin resolver, la rellena ([ProcesFinalResult.py:106-117](../ChatTester/ExperimentCode/ProcesFinalResult.py#L106-L117)). Finalmente `CoverageCal/` mide cobertura sobre los tests que sobrevivieron.

---

## 6. Conceptos clave explicados

**Método focal (focal method).** El método bajo prueba. Clave `Under_test_method` en los JSON de `RepoData`. Es la unidad de trabajo de todo el pipeline.

**Test prefix vs test oracle.** Un test = **prefijo** (montar el escenario) + **oráculo** (la aserción que decide qué es "correcto"). El hallazgo central del paper: el LLM es bueno en el prefijo y malo en el oráculo (85.5% de fallos de ejecución = aserciones malas). El oráculo se repara en `TestPrompt` ([FeedbackPrompt.py:142](../ChatTester/ExperimentCode/Deal/FeedbackPrompt.py#L142)).

**Intention prompt.** Pedir al LLM que resuma en una frase qué hace el método *antes* de generar el test (`Unit.intention_unit()`). Es *chain-of-thought* aplicado a la generación de oráculos.

**EM Parser (Error Message Parser).** Traductor de logs de Maven a datos estructurados `{mensaje, línea, clase}` ([Compile_Test_INFO.py](../ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py)), con 6 casuísticas de error distintas.

**Code Analyzer / "deep knowledge".** Programa Java (JavaParser) que devuelve solo la **API pública** de la clase que causó el error ([PublicInfo_collection.java](../ChatTester/Java_Analyzer/src/main/java/PublicInfo_collection.java)). No se mete la clase entera por el límite de contexto; solo lo que el test puede usar legítimamente.

**TestCodeShell / scaffolding.** El esqueleto de la clase de test (con `//TOFILLL` donde va el método) que aporta package + imports + ubicación correcta. El test generado nunca se compila aislado; siempre encaja en este molde.

---

## 7. Hallazgo clave para investigación de oráculos

El paper afirma en §5.2: *"Currently, we only focus on fixing compilation errors instead of execution errors"*. **Pero el código publicado sí repara fallos de ejecución (oráculos).** La clase `TestPrompt` en [FeedbackPrompt.py:142-190](../ChatTester/ExperimentCode/Deal/FeedbackPrompt.py#L142-L190):

1. Localiza la línea de la aserción que falló (vía el stack trace del XML de Surefire).
2. **Borra la aserción** y la sustituye por el marcador `[Generate an assertion statement here]`.
3. Pregunta: *"Please analyze the code logic and method intention of the Focal method, then generate a correct assertion statement in the test method."*, dándole el método focal (marcado "Cannot be modified") y la intención regenerada.

Es decir: tratan el oráculo como un hueco a rellenar condicionado a la intención en lenguaje natural, en vez de "arregla el assert" (lo que invitaría a copiar el valor "actual" y crear un oráculo tautológico). Que además oculten el `expected vs actual` del `AssertionError` refuerza esto. **Esta parte no está descrita con este nivel de detalle en el paper y es el punto de partida más citable/extensible para una investigación de oráculos.**

Preguntas abiertas que el paper no responde y que podrías explotar:
- ¿Es la intención en NL un resumen fiel del método, o a veces alucina y arrastra el error hasta la aserción reparada?
- ¿Cuántos de los oráculos "reparados" por `TestPrompt` son en realidad tautológicos (aciertan por casualidad con el valor real sin razonar la especificación)?
- El Controller decide "progreso" solo contando el número de errores de compilación. ¿Es esa la mejor señal? ¿Y para fallos de oráculo, qué señal de progreso existiría?

---

## 8. Preguntas y respuestas

**¿Cuál es el README?** [ReadMe.md](ReadMe.md): instrucciones de ejecución en 2 pasos (`InitialPhrase_Experiment.py` = Initial Test Generator; `ChatGptTester.py` = Iterative Test Refiner) + cálculo de cobertura. Incluye diagrama (`img.png`), versión visual de la Figura 7 del paper.

**¿Dependencias principales?** `openai` (API v0.x) + `tiktoken` + `pandas` + `tqdm` + `bs4` para la ruta ChatGPT; `torch` + `transformers` solo para LLMs locales (CodeLlama/CodeFuse); **JDK 1.8.0_131 + Maven + JavaParser 3.24.7** como entorno de validación. El riesgo mayor al replicar: el JDK exacto y el locale inglés forzado.

**¿Camino crítico?** `RepoData/*.json` → `InitialPhrase_Experiment.py` (2 llamadas LLM + Maven) → `result_1.json` → `ChatGptTester.py::IteratePred` (EM Parser → Code Analyzer → Prompt → LLM → Maven) → `final_result.json` → `CoverageCal`.

**¿Funciones principales que llaman a todo?** No hay un `main` global único; cada fase se lanza por separado desde su propio `if __name__ == "__main__"`, que itera sobre `projects_name` y crea el objeto orquestador (`ChatGptTester_inital` o `ChatGptTester`).

**¿Cómo interactúan los módulos?** Por ficheros JSON entre fases; por composición de objetos dentro de una fase (`ChatGptTester` usa un `Unit` y llama a `Deal.Compile_Test_INFO` y `Deal.FeedbackPrompt`, que a su vez invocan el JAR de `Java_Analyzer` vía `subprocess`).

---

## 9. Guía de instalación y ejecución

### 9.1 Requisitos de entorno

| Requisito | Versión / detalle | Por qué |
|---|---|---|
| Python | ≥ 3.7 | scripts de `ExperimentCode/` y `CoverageCal/` |
| JDK | 1.8.0_131 (Oracle/OpenJDK 8) | los 3 proyectos de `Repos/` son de esa época; versiones más nuevas de JDK pueden cambiar mensajes de error del compilador y romper el EM Parser |
| Maven | cualquier versión compatible con JDK 8 | build/test de los proyectos en `Repos/` |
| Locale del sistema/JVM | inglés (`en_US`) | el EM Parser busca literales en inglés (`"cannot find symbol"`, `"BUILD SUCCESS"`) |
| API key | OpenAI (o proxy compatible) | generación con `gpt-3.5-turbo` |
| Java_Analyzer compilado | JAR con JavaParser 3.24.7 (ya incluido en `Java_Analyzer/src/main/jarPackage/`) | Code Analyzer |

No hay `requirements.txt` en el repo. Dependencias Python detectadas por imports:

```bash
pip install openai==0.28 tiktoken pandas tqdm beautifulsoup4 lxml
# Solo si vas a usar CodeLlama-Instruct o CodeFuse (RQ6, LLMs locales):
pip install torch transformers
```

> `openai==0.28` porque el código usa la API antigua `openai.ChatCompletion.create(...)` (ver §11 para migrar a la API moderna).

### 9.2 Configuración obligatoria antes de ejecutar

Hay 4 marcadores `# TODO` en el código que **debes** editar:

1. [`ExperimentCode/InitialPhrase_Experiment.py:18`](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L18) y [`ChatGptTester.py:21`](../ChatTester/ExperimentCode/ChatGptTester.py#L21):
   ```python
   java_home = "/Library/Java/JavaVirtualMachines/jdk1.8.0_131.jdk/Contents/Home"  # ← tu ruta real de JDK 8
   ```
2. [`InitialPhrase_Experiment.py:42`](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L42) y [`ChatGptTester.py:50`](../ChatTester/ExperimentCode/ChatGptTester.py#L50):
   ```python
   openai.api_base = "https://openkey.cloud/v1"  # ← usa la oficial (https://api.openai.com/v1) o tu proxy
   openai.api_key = "SET_API_KEY"                 # ← tu clave real
   ```

También verifica que `Repos/<proyecto>` sea un repositorio git inicializado (el pipeline hace `git add . && git commit` como mecanismo de sandbox); si clonaste el repo tal cual, cada subproyecto en `Repos/` ya debería tener su propio historial git.

### 9.3 Orden de ejecución

```bash
# 1) Generación inicial (Initial Test Generator)
cd ExperimentCode
python InitialPhrase_Experiment.py
# Produce: ./Contain_intention/<proyecto>/{GeneratedTest,LogINFO,Surefire_reports,result_1.json}
#      o:  ./No_intention/<proyecto>/... si Intention_TAG = False en el script

# 2) Refinamiento iterativo (Iterative Test Refiner)
python ChatGptTester.py
# Lee result_1.json de la fase 1; produce:
# ./Iterate/<proyecto>/{GeneratedTest,LogINFO,Surefire_reports,RepairProcess,final_result.json,
#                       RepairCompile.json,RepairTest.json}
# También corre automáticamente ProcesFinalResult al final de cada proyecto.

# 3) Cálculo de cobertura
cd ../CoverageCal
python Mergy.py            # fusiona los tests generados dentro de las clases de test del proyecto
python scripts/jacoco.py   # inyecta JaCoCo, corre `mvn clean test`, extrae cobertura del HTML
```

Notas prácticas:
- `Intention_TAG` en el `if __name__ == "__main__"` de `InitialPhrase_Experiment.py` controla si usas el prompt con intención (`Contain_intention`, la técnica completa) o sin ella (`No_intention`, el baseline "ChatGPT básico" del paper).
- `projects_name` en ambos scripts es la lista de archivos `.json` de `RepoData/` a procesar; edítala para correr solo un proyecto mientras pruebas.
- Cada corrida **borra y recrea** las carpetas de salida (método `boolean()` en ambas clases hace `shutil.rmtree` + `os.makedirs`). Guarda copias si quieres comparar corridas.
- El bucle hace `git commit` / `git restore --hard` + `git clean -fd` sobre `Repos/<proyecto>` en cada iteración: **no dejes cambios sin commitear en esos repos antes de correr el pipeline**, se perderán.

### 9.4 Cómo verificar que una corrida funcionó

```bash
# ¿Cuántos tests compilaron/pasaron en la fase 1?
python -c "
import json
with open('ExperimentCode/Contain_intention/Zappos_zappos-json/result_1.json') as f:
    lines = [json.loads(l) for l in f]
print('Total:', len(lines))
print('Compilan:', sum(l['Compile'] for l in lines))
print('Pasan:', sum(l['Test'] for l in lines))
"

# ¿Cuántas iteraciones tardó de media el refinamiento?
python -c "
import json
with open('ExperimentCode/Iterate/Zappos_zappos-json/final_result.json') as f:
    lines = [json.loads(l) for l in f]
its = [l['IterateTimes'] for l in lines]
print('Media de iteraciones:', sum(its)/len(its))
print('Pasan tras refinamiento:', sum(l['Test_result'] for l in lines), '/', len(lines))
"
```

---

## 10. Guía de replicación con datos propios

Si quieres correr ChatTester (o tu propia variante) sobre proyectos Java distintos a los 3 incluidos, necesitas reconstruir la tubería de extracción que generó `RepoData/*.json`. El paper la describe en §3.1; aquí el desglose operativo:

### 10.1 Qué debe tener cada entrada del dataset

Mirando `Under_test_method` en los JSON existentes, por cada método candidato necesitas extraer (con JavaParser, igual que `Java_Analyzer/`):

- `Class_declaration`, `Filed` (campos), `constructors`, `all_method_signature` — contexto de la clase contenedora.
- `Method_body`, `Method_statement`, `Method_name`, `Parameter_num` — el método focal en sí.
- `project_path` — ruta al `.java` real + `###<nombre del test>` como separador (convención usada en todo el código, ej. `.../Foo.java###testBar`).
- `Junit_version` (4 o 5) — determina los flags de Maven (`-Dtest.engine=junit-jupiter` si es 5).

Y por cada test correspondiente (`Test_method`):

- `TestCodeShell` — el archivo de test completo con el cuerpo del método vaciado y `//TOFILLL` como marcador de inserción. **Esta es la pieza más importante de replicar**: es lo que garantiza que el test generado aterrice con el `package`/imports/anotaciones correctos.
- `Test_import`, `scaffoldingCode`, `TestInfo` (ruta original), `TestMethodBody`.

### 10.2 Criterio de emparejamiento método↔test (§3.1 del paper)

1. Para cada proyecto, localizar las clases de test: cualquier clase que contenga al menos un método anotado `@Test`.
2. Para cada método de test `testFunction()` en `FooTest.java`, buscar el método focal `function()` en `Foo.java` (mismo nombre base de clase, sin sufijo `Test`).
3. Si hay ambigüedad (varios métodos con el mismo nombre), desambiguar por número y tipo de parámetros.
4. Descartar pares sin correspondencia clara — el paper prefiere precisión sobre cobertura del dataset (de 1,748 pares candidatos en 185 proyectos, usaron 1,000 para el estudio empírico y otros 100 para evaluación de ChatTester).

### 10.3 Pasos concretos para construir tu propio `RepoData/<proyecto>.json`

1. Clona el proyecto Java (debe compilar con Maven en tu entorno).
2. Corre un extractor JavaParser (puedes partir de `Java_Analyzer/src/main/java/PublicInfo_collection.java` como plantilla) que recorra el AST y produzca, por cada clase de test encontrada, los campos listados en 10.1.
3. Genera el `TestCodeShell` de cada clase de test: toma el archivo `.java` de test original, localiza el método específico que vas a regenerar, bórralo del cuerpo y deja `//TOFILLL` en su lugar (mantén el resto de métodos de test intactos si hay varios).
4. Serializa todo como una lista de objetos `{"Under_test_method": {...}, "Test_method": {...}}`, un objeto por par método-test, y guárdalo en `RepoData/<nombre_proyecto>.json`.
5. Añade el nombre del proyecto a la lista `projects_name` en `InitialPhrase_Experiment.py` y `ChatGptTester.py`.
6. Asegúrate de que `Repos/<nombre_proyecto>` exista con el código fuente y sea un repo git (para el mecanismo de sandbox).

### 10.4 Adaptar a otro lenguaje (Python, etc.)

El paper reporta (Threats to Validity, §7) que aplicaron ChatTester también a un dataset de Python (HumanEval), mejorando la tasa de ejecución exitosa de 31.7% a 43.2%. La adaptación conceptual:
- El "Compilador" pasa a ser el intérprete/`pytest` — ya no hay fase de compilación separada, solo ejecución.
- El EM Parser debe parsear tracebacks de Python en vez de logs de Maven (estructura distinta pero el mismo principio: tipo de excepción + línea + símbolo involucrado).
- El Code Analyzer (JavaParser) se sustituiría por `ast` de Python o `libcst` para extraer la firma pública de módulos/clases.

---

## 11. Guía de migración a un LLM moderno

El único punto de contacto con el modelo es la clase `Unit` (duplicada en `InitialPhrase_Experiment.py` y `ChatGptTester.py`). Los métodos a reemplazar:

| Método | Qué hace | Qué cambiar |
|---|---|---|
| `Unit.method_pred_unit(prompt, repair_TAG)` | Llama al LLM para generar/reparar un test | Sustituir el bloque `if "gpt-3.5" in model_path: openai.ChatCompletion.create(...)` por tu SDK actual |
| `Unit.intention_unit(PL_Focal_Method, focal_method_name)` | Llama al LLM para inferir la intención | Igual, mismo cambio de SDK |
| `Unit.return_code(gen_cont)` | Extrae el método Java de la respuesta en texto libre | Puedes simplificarlo drásticamente si usas **salida estructurada** (tool use / structured output) en vez de parsear bloques ` ``` ` con regex |

Ejemplo de migración a la API moderna de Anthropic (Claude) conservando la misma interfaz:

```python
import anthropic
client = anthropic.Anthropic(api_key="...")

def method_pred_unit(self, ask_test_method_prompt, repair_TAG=False):
    system = ("I want you to play the role of a professional who repairs buggy lines of the test method. "
              "Unnecessary import statement can be removed.") if repair_TAG else \
             "I want you to play the role of a professional who writes Java test method."
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=1024,
        temperature=0,
        system=system,
        messages=[{"role": "user", "content": ask_test_method_prompt}],
    )
    generated_content = response.content[0].text
    return self.return_code(generated_content)
```

Recomendaciones si migras:
- **Usa salida estructurada** (JSON schema / tool use) para el método generado en vez de pedir bloques ` ``` ` y parsear con regex + conteo de llaves — elimina de un plumazo la parte más frágil del código original (`return_code`).
- Conserva `temperature=0` para reproducibilidad, y repite cada experimento ≥3 veces como hace el paper (aleatoriedad residual del muestreo/backend).
- Si migras la parte de compilación, considera reemplazar el `grep "BUILD SUCCESS"` por el **código de salida del proceso** (`subprocess.run(...).returncode == 0`) — es más robusto que buscar texto en la salida.

---

## 12. Troubleshooting

| Síntoma | Causa probable | Solución |
|---|---|---|
| El EM Parser no detecta ningún error aunque `mvn` falló | Locale del sistema no es inglés | Verifica `JAVA_TOOL_OPTIONS='-Duser.language=en -Duser.country=US'` esté realmente activo en el proceso hijo |
| `mvn test-compile` falla con "Could not resolve dependencies" | Repositorio Maven local incompleto | El código ya reintenta con `mvn clean install`; si persiste, revisa conectividad a Maven Central o el `settings.xml` |
| El pipeline "pierde" cambios en `Repos/<proyecto>` | El sandbox git hace `restore` + `clean -fd` en cada iteración | Nunca dejes trabajo sin commitear en esos repos antes de correr el pipeline; son tratados como descartables |
| `openai.error.RateLimitError` o timeouts | Límite de tasa de la API / proxy caído | Añade backoff/retry alrededor de `method_pred_unit`; el código original no tiene reintentos |
| El test generado nunca tiene `@Test` | El LLM devolvió el método sin anotación | Ya está cubierto: `return_code` añade `@Test\n` automáticamente si falta ([InitialPhrase_Experiment.py:404](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L404)) |
| El bucle iterativo no termina nunca / tarda demasiado | Presupuesto de iteraciones muy alto para tu caso | Ajusta los límites `iter > 3`, `IterTest > 5`, `TotalIter > 30` en [ChatGptTester.py:306](../ChatTester/ExperimentCode/ChatGptTester.py#L306) |
| `jacoco.py` falla al parsear el HTML | Cambios en la estructura de `target/jacoco-report/index.html` entre versiones de JaCoCo | Revisa que la versión de JaCoCo usada en `pom.xml` del proyecto coincida con la esperada por `extract_jacoco_coverage_info` (busca `<table class="coverage">`) |

---

## 13. Checklist de replicación

- [ ] JDK 1.8 instalado y `java_home` apuntando a él en ambos scripts.
- [ ] Locale/`JAVA_TOOL_OPTIONS` en inglés confirmado.
- [ ] Maven funcional y con acceso a los repositorios necesarios (o repos locales cacheados).
- [ ] `openai.api_key` (o SDK equivalente) configurado; decidir API oficial vs. proxy.
- [ ] `Repos/<proyecto>` es un git repo limpio (sin cambios sin commitear) antes de cada corrida.
- [ ] `RepoData/<proyecto>.json` con los campos mínimos de §10.1 si usas un dataset propio.
- [ ] `projects_name` actualizado en `InitialPhrase_Experiment.py` y `ChatGptTester.py`.
- [ ] Fase 1 corrida y `result_1.json` verificado (conteo de compilables/pasan).
- [ ] Fase 2 corrida y `final_result.json` verificado (media de iteraciones, tasa de éxito final).
- [ ] `CoverageCal/Mergy.py` + `scripts/jacoco.py` corridos si te interesa la métrica de cobertura.
- [ ] Si migras de LLM: `Unit.method_pred_unit` e `Unit.intention_unit` actualizados y probados con `temperature=0` en al menos 3 repeticiones.

---

## 14. Resumen, debilidades y next steps

**Qué es ChatTester, en una frase:** un bucle *while* que alterna entre pedirle código a un LLM y compilarlo/ejecutarlo con Maven, usando los mensajes de error reales como "profesor" que corrige al LLM — con un paso extra de "pensar la intención primero" para mejorar los oráculos.

**Punto de extensión más valioso para investigación de oráculos:** la clase `TestPrompt` (§7), que regenera aserciones condicionadas a la intención en NL ocultando el valor real observado — evita el oráculo tautológico. Ahí puedes innovar con mejores señales de intención, oráculos basados en propiedades/metamórficos, o métricas para detectar cuántos oráculos "reparados" son en el fondo tautológicos.

**Si tuviera que reimplementar esto desde cero, cambiaría:**
1. Salida estructurada del LLM (JSON schema) en vez de parsing por regex + balanceo de llaves.
2. Códigos de salida de proceso (`returncode`) en vez de `grep "BUILD SUCCESS"` en texto.
3. Diagnósticos del compilador Java vía API (`javax.tools.JavaCompiler`) en vez de logs de texto — elimina la dependencia del locale.
4. Compilación incremental (solo el módulo/clase afectada) en vez de recompilar el proyecto completo en cada iteración — el propio paper lo señala como mejora obvia de eficiencia.
5. Eliminar `os.chdir()` global para permitir paralelización real entre proyectos/métodos.

**Recursos:**
- Paper completo: `grupo_1_2305.04207v3.pdf` (especialmente §5, pp. 12-16, Figuras 7-9, para las plantillas de prompts).
- [Repo complementario ChatTESTER](https://github.com/yz-qiang/ChatTESTER) con el dataset completo de 185 proyectos (1,748 pares).
- JavaParser docs (para extender el Code Analyzer) y documentación de JaCoCo (para la parte de cobertura).
