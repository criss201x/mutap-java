# Arquitectura y guía de replicación

Documento de ingeniería, dirigido a alguien que no participó en el desarrollo y necesita **entender el sistema y volver a correrlo**. No repite los hallazgos científicos (para eso están [INFORME_EVIDENCIA.md](INFORME_EVIDENCIA.md), [INFORME_ABLACION_ABC.md](INFORME_ABLACION_ABC.md) e [INFORME_ESCALA_F7.md](INFORME_ESCALA_F7.md)); explica **cómo está construido lo que los produjo**.

---

## 1. Qué hace el sistema, en un párrafo

Dado un **método focal** de un proyecto Java, el sistema le pide a un LLM que escriba una suite de pruebas JUnit 4, la somete a un proceso de refinamiento, y mide qué tan buena es contando cuántos **mutantes** (variantes del método focal con un operador alterado) logra detectar. Existen **tres condiciones** que comparten todo el tronco y difieren en una sola variable —la señal que guía el refinamiento— y el experimento compara esas tres. Todo corre dentro de un contenedor Docker con JDK 8 y Maven reales: no hay simulación, cada veredicto sale de un `mvn test` que efectivamente se ejecutó.

| Condición | Señal de fortalecimiento | Bucle |
|---|---|---|
| **A** | ninguna | una sola pasada |
| **B** | mutantes supervivientes inyectados en el prompt | iterativo |
| **C** | agente crítico semántico (nunca ve un mutante) | iterativo |

---

## 2. Topología de despliegue

Antes de las capas de software, dónde corre cada cosa. El experimento es *un orquestador Python que invoca una toolchain Java/Maven local y habla HTTP con un modelo*: no hay base de datos ni servicio web, así que **una sola imagen** lleva todo el runtime y Compose actúa como envoltorio (fija entorno, volúmenes y red).

```
┌──────────────────────────────── HOST (Linux) ──────────────────────────────────┐
│                                                                                │
│  ollama serve  (nativo, GPU)  ──  127.0.0.1:11434                              │
│            ▲                                                                   │
│            │  HTTP · network_mode: host                                        │
│            │  (dentro del contenedor, "localhost" ES el loopback del host)     │
│  ┌─────────┴──────────────────────────────────────────────────────────────┐    │
│  │ docker-compose · service: runner    imagen mutap-on-chattester:jdk8    │    │
│  ├────────────────────────────────────────────────────────────────────────┤    │
│  │ HORNEADO EN LA IMAGEN  (solo código propio — terceros nunca)           │    │
│  │   Temurin JDK 8 · Maven 3.9.9 · Python 3 · locale en_US.UTF-8          │    │
│  │   /opt/mutap/mutap_java/   orquestador + condiciones A · B · C         │    │
│  │   /opt/mutap/docker/       entrypoint · bootstrap                      │    │
│  │   …/java_tools/target/javatools.jar   fat jar, build-time              │    │
│  │       FocalMethodMutator · AssertionSplitter · AssertionRepairer       │    │
│  │       FocalMethodLister  · AssertionKinds   (JavaParser 3.24.7)        │    │
│  │                                                                        │    │
│  │ EFÍMERO                                                                │    │
│  │   /work/Repos/<sujeto>   copiar → git init → operar → rmtree           │    │
│  │                          el árbol del host nunca se toca               │    │
│  └─┬─────────────┬─────────────────┬────────────────────────┬─────────────┘    │
│    │ named       │ bind            │ bind ro                │ bind ro          │
│    ▼             ▼                 ▼                        ▼                  │
│ ┌────────┐  ┌────────────┐  ┌────────────────┐  ┌──────────────────────────┐   │
│ │m2-cache│  │   ./out    │  │  ChatTester/   │  │ defects4j/project_repos  │   │
│ │ Maven  │  │ artefactos │  │ Repos·RepoData │  │     (repos bare git)     │   │
│ └────────┘  └──┬─────────┘  │  MuTAP/ (ref)  │  └───────────┬──────────────┘   │
│                │            └────────────────┘              │                  │
│                │              sujetos F0–F6                 │ clonar a tag     │
│                │                                            │ fijado           │
│                │  out/d4j_subjects/   ◄─────────────────────┘                  │
│                │      sujetos F7 (d4j_provision.py)                            │
│                │  out/{f4,a,c}-real/    corridas por condición                 │
│                │  out/f7_grid_ledger*.json · f7_analysis_*.json                │
└────────────────────────────────────────────────────────────────────────────────┘

   [ service: llm ] — declarado y COMENTADO en compose (Opción B): Ollama en
   contenedor sobre la red de usuario `mutap-net`, para una máquina sin Ollama
   nativo utilizable. No se activó: la Opción A reutiliza la GPU del host y los
   modelos ya descargados, sin tocar la configuración de Ollama.
```

**Las tres decisiones de topología que hay que entender para replicar:**

1. **`network_mode: host`, no una red de usuario.** Ollama enlaza por defecto a `127.0.0.1:11434`, que es *loopback*: un contenedor en red bridge no puede alcanzarlo (la puerta de enlace `172.17.0.1` es otra interfaz, y Ollama rechaza la conexión). `network_mode: host` lo resuelve con cero cambios en el host. Es específico de Linux, y es **mutuamente excluyente** con `networks:`.
2. **Nuestro código va horneado en la imagen; el de terceros nunca.** `COPY mutap_java/` en el Dockerfile. Los árboles de terceros (ChatTester, MuTAP, los repos de Defects4J) se montan **read-only** en tiempo de ejecución. Es la separación de licencias sostenida desde F0: el repo versiona solo código propio. El bind mount de `mutap_java/` existe pero está comentado, como conveniencia de desarrollo.
3. **Dos fuentes de sujetos conviven.** Los de F0–F6 salen del montaje RO de ChatTester; los de F7 los produce `d4j_provision.py` clonando a tags fijados dentro de `out/`, que es un bind mount de escritura. Ambos terminan en el mismo layout Maven que `sandbox.open_subject` entiende, así que el arnés no distingue entre ellos.

*(Las tres son desviaciones respecto de la topología planificada en F0, que preveía un servicio `llm` en una red de usuario, el código montado por bind y las herramientas Java como `.class` dentro del módulo de ChatTester. El plan original y el registro de qué cambió y por qué están en FASE_0_ENTORNO.md §3.1 y §10.)*

---

## 3. Arquitectura en capas

El sistema es un **pipeline por capas con dependencias estrictamente descendentes**. Ninguna capa importa de una superior; eso es lo que permite probar la lógica de decisión sin Maven y sin modelo.

```
┌───────────────────────────────────────────────────────────────────────────┐
│ 0 · CONTROL DE LOTE  (host + contenedor)                                  │
│    brazo.sh · progreso.sh          run_grid.py  ·  analyze_grid.py        │
│    lanzar/pausar/reanudar          rejilla resumible   reducción a tablas │
└──────────────────────────┬────────────────────────────────────────────────┘
                           │  1 subprocess por celda (sujeto × condición × rep)
                           ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ 1 · PUNTOS DE ENTRADA POR CONDICIÓN                                       │
│    run_a.py  (A)        run_experiment.py  (B)        run_c.py  (C)       │
│    Cada uno: abre sandbox, congela conjunto-señal, corre, mide, persiste  │
└────────┬────────────────────────┬─────────────────────────┬───────────────┘
         │                        │                         │
         │ (sin bucle)            ▼                         ▼
         │              ┌───────────────────┐    ┌────────────────────────┐
         │              │ orchestrator.py   │    │ critic_loop.py         │
         │              │ bucle Algoritmo 1 │    │ bucle del crítico      │
         │              │ StopReason        │    │ CriticStopReason       │
         │              └─────────┬─────────┘    └───────┬────────────────┘
         │                        │                      │
         │                        │              ┌───────▼──────────────┐
         │                        │              │ critic_agent.py      │
         │                        │              │ ░ BARRERA DE         │
         │                        │              │ ░ AISLAMIENTO ░      │
         │                        │              │ función pura, no     │
         │                        │              │ importa nada de      │
         │                        │              │ mutación/ejecución   │
         │                        │              └──────────────────────┘
         ▼                        ▼                      ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ 2 · TRONCO COMPARTIDO   (byte-idéntico en A, B y C — es la variable de     │
│                          control del experimento)                         │
│    prompts.py          plantillas de prompt (puras)                       │
│    orchestrator.py     extract_candidate · compile_repair · shell helpers │
│    behavior_repair.py  anclaje semántico contra el PUT prístino           │
│    shell.py            clase JUnit4 mínima con marcador //TOFILL          │
└──────────────────────────┬────────────────────────────────────────────────┘
                           ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ 3 · MEDICIÓN                                                              │
│    mutation.py        genera · dedup · filtra nonatos · CONGELA           │
│    partition.py       división disjunta señal/evaluación (pura, sembrada) │
│    mutation_score.py  swap → medir → reset;  MS = muertos/(muertos+vivos) │
│    measure_suite.py   invariante de regresión + filtro D6.3 + puntaje     │
└──────────────────────────┬────────────────────────────────────────────────┘
                           ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ 4 · ARNÉS DE EJECUCIÓN                                                    │
│    sandbox.py    copia efímera + git como transacción (commit/reset)      │
│    maven.py      dos fases: test-compile, luego test -Dtest=<clase>       │
│    surefire.py   parsea el XML → veredicto + expected/actual SIN enmascarar│
│    subject.py    resuelve rutas Maven y el FocalMethodEntry               │
│    model.py      tipos del contrato (Verdict, MutantVerdict, RepairAction)│
└──────────────────────────┬────────────────────────────────────────────────┘
                           ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ 5 · HERRAMIENTAS JAVA   (javatools.jar — JavaParser 3.24.7 + Gson 2.10.1) │
│    FocalMethodMutator   ROR · LCR · COD · INC, un operador a la vez       │
│    AssertionSplitter    1 método @Test → 1 sonda por aserción             │
│    AssertionRepairer    método + plan → método reconstruido               │
│    FocalMethodLister    lista métodos focales de un .java (sujetos sin    │
│                         RepoData)                                         │
│    AssertionKinds       política compartida: qué ES una aserción y de qué │
│                         tipo (fuente única de verdad splitter↔repairer)   │
└───────────────────────────────────────────────────────────────────────────┘

        ┌──────────────────────────────────────────────────────────┐
   ◄────┤ TRANSVERSAL · llm.py — fachada del modelo                │
        │  Protocolos:  LLM.complete()  ·  StructuredLLM.complete_ │
        │               structured()                               │
        │  Decorador:   LoggingLLM  (registra TODA llamada)        │
        │  Dobles:      FixtureLLM · ScriptedLLM · ScriptedCritic  │
        │  Real:        OllamaLLM (HTTP, stdlib urllib)            │
        │  Fábrica:     make_llm()  ← resuelve por variables de    │
        │                             entorno, nunca hardcodeado   │
        └──────────────────────────────────────────────────────────┘
```

### Por qué importa la dirección de las dependencias

Tres consecuencias de diseño que se pagan en cada capa y que conviene entender antes de tocar el código:

1. **La lógica de decisión no toca Maven.** `orchestrator.should_stop`, `LoopState.next_survivor`, `behavior_repair.decide_action`, `partition.partition` y todos los helpers de texto son funciones puras. Por eso las 13 suites de `tests/` corren en el host sin contenedor, sin red y en segundos.
2. **La barrera de aislamiento de C es arquitectónica.** `critic_agent.py` no importa `mutation`, `mutation_score`, `surefire`, `maven`, `sandbox` ni `behavior_repair`; `tests/test_critic_agent.py` inspecciona esa lista de imports **sobre el AST**. Cruzar la barrera es un test en rojo, no un descuido de revisión.
3. **El tronco es literalmente el mismo objeto de código en las tres condiciones.** `critic_loop.refine()` llama a `orchestrator.compile_repair` y `behavior_repair.repair` — no son reimplementaciones paralelas. Si divergieran, la comparación A/B/C dejaría de tener una sola variable.

---

## 4. Componentes

### 4.1 Núcleo del experimento

| Módulo | Responsabilidad | Estado |
|---|---|---|
| `run_a.py` / `run_experiment.py` / `run_c.py` | Punto de entrada de una condición: abre sandbox, congela el conjunto-señal, particiona, corre, mide, persiste artefactos + `meta.json` | con efectos |
| `orchestrator.py` | Bucle de aumentación (Algoritmo 1 de MuTAP) + todos los helpers de texto del tronco | mixto |
| `critic_loop.py` | Bucle de C: misma forma que B, distinta señal. Regla de no-reutilización, detección de duplicado post-reparo | con efectos |
| `critic_agent.py` | Contexto del crítico y parseo de su JSON. **Función pura sin acceso al arnés** | puro |
| `behavior_repair.py` | *Intended Behavior Repair*: divide en sondas, ejecuta contra el PUT prístino, decide KEEP/FLIP/REWRITE/DISCARD, reconstruye | con efectos |
| `prompts.py` | Plantillas `initial_prompt` y `augmented_prompt` | puro |

### 4.2 Medición

| Módulo | Responsabilidad |
|---|---|
| `mutation.py` | Genera mutantes, deduplica byte-idénticos, filtra **nonatos** (los que no compilan), escribe `signal_set.json` **congelado** |
| `partition.py` | División disjunta y estratificada por `(operador, línea)`, sembrada. **Puro** |
| `mutation_score.py` | Bucle swap→medir→reset por mutante; agrega veredictos con precedencia `KILLED > PROBLEMATIC > SURVIVED` |
| `measure_suite.py` | Verifica el invariante de oráculo de regresión, aplica el filtro D6.3 (solo A), calcula el puntaje final |

### 4.3 Arnés

| Módulo | Responsabilidad | Detalle no obvio |
|---|---|---|
| `sandbox.py` | Copia efímera del sujeto + git como transacción | Borra `src/test/java` del sujeto: la suite inyectada debe ser la **única** fuente de test |
| `maven.py` | Ejecuta Maven en dos fases con timeout duro | Corre `-o` (offline) con **un** reintento online si detecta artefacto no cacheado |
| `surefire.py` | Parsea el XML de Surefire | **No enmascara** `expected`/`actual` — al revés que ChatTester, porque la reparación los necesita |
| `subject.py` | Resuelve `FocalMethodEntry` y rutas Maven | Dos fuentes: `RepoData` (ChatTester) o `d4j` (parseo del fuente) |
| `shell.py` | Renderiza la clase de prueba con `//TOFILL` | Trae un bloque `java.util.*` explícito por defecto |
| `model.py` | Tipos del contrato entre capas | Separa `infra_error` de veredicto científico |

### 4.4 Infraestructura de escala (F7)

| Módulo / script | Responsabilidad |
|---|---|
| `run_grid.py` | Rejilla resumible. Ledger atómico, chequeo previo de disponibilidad del LLM, rechazo si la semilla no coincide |
| `analyze_grid.py` | Reduce ledger + artefactos a las tablas del informe |
| `d4j_provision.py` | Clona los proyectos sujeto desde repos bare de Defects4J en **tags fijados** |
| `subject_survey.py` / `subject_screen.py` | Cribado en dos etapas: superficie de mutación (barato) → margen bajo condición A (caro) |
| `brazo.sh` / `progreso.sh` | Lanzador desatendido (start/pause/retry/log) y reporte de progreso de solo lectura, **desde el host** |

### 4.5 Compuertas (gates)

Cada fase dejó una compuerta ejecutable. **No son tests unitarios: corren contra Maven real** y son la forma de verificar que una replicación está sana antes de gastar horas de cómputo.

| Comando | Qué prueba | Checks |
|---|---|---|
| `unit` | Toda la lógica pura, en el host | 13 módulos |
| `gate-f1` | Inyectar → compilar → ejecutar → clasificar | 10/10 |
| `gate-f2` | Generación de mutantes + MS | 8/8 |
| `gate-f3` | Reparación de comportamiento | 10/10 |
| `gate-f4` | Bucle de aumentación con LLM guionizado | 10/10 |
| `gate-f5-repair` | Portabilidad a un 2.º sujeto | 9/9 |
| `gate-f6-critic` | Bucle de C + filtro de A | 24/24 |
| `gate-f7-partition` | Disjunción señal/evaluación | 13/13 |

---

## 5. Flujo de datos

### 5.1 Una celda de condición B, de principio a fin

```
run_experiment.py
│
├─ sandbox.open_subject(SUBJECT)
│     copytree(RO → /work) → strip_evosuite(pom) → rm -rf src/test/java
│     → git init → git commit "sandbox baseline"          ⟵ PUNTO DE RESET
│
├─ subject.load_entry_for_run()  →  FocalMethodEntry
│     {package_name, method_statement, method_body, test_import}
│
├─ CONGELAR EL CONJUNTO-SEÑAL   (una sola vez; nunca se regenera)
│     mutation.run_mutator()       FocalMethodMutator → mutant_mNNN.java + manifiesto
│     mutation.dedup()             descarta mutantes byte-idénticos
│     mutation.filter_stillborn()  mvn test-compile por candidato → compiles:bool
│     mutation.build_signal_set()  → signal_set.json          ⟵ CONGELADO
│     partition.partition_signal_set(seed)
│                                  → signal_ids / eval_ids    ⟵ DISJUNTOS
│
├─ orchestrator.run_loop(loop_mutants = M_signal)
│    │
│    ├─ RONDA 0   prompts.initial_prompt → LLM → refine() → suite[0]
│    │            medir M_signal completo → killed/survived/problematic
│    │
│    └─ RONDA i   sm = next_survivor()  (de M_signal; jamás reutilizado)
│                 prompts.augmented_prompt(suite actual + mutante VERBATIM)
│                 → LLM → refine() → suite.append() → git commit
│                 re-medir solo los NO muertos  (monotonicidad)
│                 ↺ hasta  NO_UNUSED_SURVIVORS | ROUND_BUDGET
│                          | MS_100 | NOTHING_MEASURABLE
│
└─ measure_suite.measure_final_suite(eval_mutants = M_eval)
      → eval_ms                                   ⟵ EL NÚMERO QUE SE REPORTA
```

### 5.2 `refine()` — el tronco, en detalle

Es el corazón compartido. Idéntico en las tres condiciones (A lo usa sin el paso de reparación de comportamiento).

```
refine(respuesta_cruda_del_modelo)
│
├─ extract_candidate()                          ← ÚNICO camino respuesta → candidato
│    extract_method()             quita el cerco ```java ... ```
│    split_imports()              separa líneas import del cuerpo
│    unwrap_class()               si respondió una clase entera, baja a sus miembros
│    normalize_to_single_method() fusiona varios @Test en uno   [B y C]
│      · o normalize_to_methods() los mantiene separados        [A únicamente]
│    rename_test_method()         nombre único por ronda (evita colisión)
│    ⚠ si no hay ningún @Test → devuelve el candidato ANTERIOR (fallback)
│
├─ compile_repair(budget=MUTAP_COMPILE_BUDGET)
│    ⟳  mvn test-compile
│       ¿falla? → repair_prompt(candidato, error del compilador) → LLM
│                 (invita explícitamente a agregar imports)
│    → primera versión que compila, o None con el último error persistido
│
└─ behavior_repair.repair()                     ← el anclaje semántico  [solo B y C]
     AssertionSplitter   1 método → N sondas (prefijo compartido + 1 aserción)
     mvn test            TODAS las sondas en UNA pasada, contra el PUT PRÍSTINO
     decide_action()     veredicto × tipo de aserción → acción:
                           PASS                        → KEEP
                           ASSERT_FAIL + TRUE/FALSE    → FLIP
                           ASSERT_FAIL + EQUALS        → REWRITE (con el valor real)
                           ASSERT_FAIL + EQUALS_NONLIT → DISCARD
                           RUNTIME_ERROR / SKIPPED     → DISCARD
     AssertionRepairer   método + plan → método reconstruido
     ⚠ si TODAS se descartan → iut_src=None → regenerate
```

**La propiedad que este paso garantiza** es el *invariante de oráculo de regresión*: toda aserción que sobrevive pasa contra el método focal sin mutar. Es lo que convierte una suite generada en un oráculo. Condición A no lo tiene, y por eso su medición necesita el filtro post-hoc de `measure_suite` — sin él, una suite fácticamente incorrecta reporta un MS inflado (queda registrado como `ms_unfiltered` para que la inflación sea auditable).

### 5.3 La partición señal/evaluación

Es el núcleo metodológico de F7. Sin ella, B se puntúa sobre los mismos mutantes que se le mostraron.

```
                    signal_set.json   (N mutantes que compilan)
                              │
              partition(seed, estrato = (operador, línea))
                              │
            ┌─────────────────┴─────────────────┐
            ▼                                   ▼
      M_signal  (~N/2)                    M_eval  (~N/2)
            │                                   │
   SOLO B lo ve:                       NADIE lo ve durante el bucle
    · siembra de prompts                 · A no lo necesita
    · medición interna por ronda         · C nunca ve mutante alguno
      (loop_ms — NO se reporta)          · B nunca es sembrado desde aquí
            │                                   │
            └───────────────┐   ┌───────────────┘
                            ▼   ▼
                  A, B y C se puntúan AQUÍ
                    → `eval_ms` / `ms`
                    EL NÚMERO REPORTADO
```

La estratificación no es cosmética: asignar al azar dejaría toda una rama del método focal de un solo lado y las mitades dejarían de medir cosas comparables. `partition.select()` **lanza excepción** si el conjunto no fue particionado, en vez de caer silenciosamente al conjunto completo — precisamente el sesgo que el módulo existe para eliminar.

### 5.4 La transacción del sandbox

Cada operación que ensucia el árbol se deshace explícitamente. Es lo que permite medir 30 mutantes en secuencia sin contaminación cruzada.

```
open_subject()  ─── copytree ── strip_evosuite ── rm src/test ── git init ── commit
                                                                              │
   ┌──────────────────────────────────────────────────────────────────────────┘
   │
   ├─► escribir mutante sobre el focal ─► mvn ─► leer veredicto ─► ws.reset()
   │       (git restore . && git clean -fdq  →  vuelve al último commit)
   │
   ├─► ws.commit("ronda i: +AUT")   ⟵ mueve el punto de reset hacia adelante
   │
   └─► al salir del context manager: shutil.rmtree(copia entera)
```

---

## 6. Entradas

### 6.1 Entradas de datos

| Entrada | Origen | Versionada | Notas |
|---|---|---|---|
| **Proyectos sujeto (F0–F6)** | `ChatTester/Repos/` montado RO | ❌ | All-rights-reserved; se reconstruye vía `THIRD_PARTY.md` |
| **`RepoData/*.json`** | `ChatTester/RepoData/` montado RO | ❌ | Da package, statement, cuerpo, imports del método focal |
| **Proyectos sujeto (F7)** | repos bare de Defects4J, clonados a tag fijado | ❌ (regenerable) | Solo como **fuente de proyectos**; el framework Defects4J no se usa |
| **`subjects_f7.json`** | `mutap_java/` | ✅ **sí** | Los 15 sujetos congelados **son el diseño experimental** |
| **`critic_prompt_v1.txt`** | `mutap_java/` | ✅ sí | Congelado; su SHA-256 va en cada `meta.json` |
| **`fixtures/*.java`** | `mutap_java/fixtures/` | ✅ sí | Respuestas canned del doble determinista |
| **Modelo LLM** | Ollama nativo del host | ❌ | `qwen2.5-coder:14b` (principal), `deepseek-coder-v2:16b` (brazo) |

### 6.2 Entradas de configuración (variables de entorno)

| Variable | Efecto | Default |
|---|---|---|
| `LLM_PROVIDER` | `fixture` \| `local` \| (`openai`/`anthropic` diferidos) | `fixture` |
| `LLM_MODEL` | Etiqueta del modelo en Ollama | `qwen2.5-coder:14b` |
| `LLM_BASE_URL` | Endpoint de Ollama | `http://localhost:11434` |
| `LLM_TEMPERATURE` | Temperatura | `0` |
| `MUTAP_SUBJECT` / `_CLASS` / `_METHOD` | Qué sujeto correr | isNumber (Zappos) |
| `MUTAP_SUBJECT_SOURCE` | `repodata` \| `d4j` | `repodata` |
| `MUTAP_PACKAGE` / `MUTAP_STATEMENT` | Requeridos si la fuente es `d4j` | — |
| `MUTAP_PARTITION_SEED` | **Activa la partición.** Vacío ⇒ comportamiento pre-F7 | vacío |
| `MUTAP_COMPILE_BUDGET` | Reintentos de reparación de compilación | `2` |
| `F7_REPETITIONS` / `F7_CONDITIONS` / `F7_SUBJECTS` | Alcance de la rejilla | `3` / `A,B,C` / todos |
| `MUTAP_ANALYZE_MODEL` | Qué modelo analizar | `qwen2.5-coder:14b` |

---

## 7. Salidas

### 7.1 Artefactos por corrida

Cada corrida escribe un directorio con marca de tiempo: `out/{a-real|f4-real|c-real}/<Clase>_<método>/<YYYYMMDDTHHMMSSZ>/`.

| Artefacto | Contenido | Para qué sirve |
|---|---|---|
| `meta.json` | modelo, proveedor, **semilla de partición**, hash del prompt del crítico, timestamp | **Discrimina corridas de distintos modelos** — los directorios no están namespaced por modelo |
| `signal_set.json` | Conjunto congelado + los IDs de cada mitad | Reproducibilidad de la medición |
| `llm_calls.jsonl` | **Toda** llamada al modelo: prompt, respuesta, segundos | Auditoría completa; lo escribe `LoggingLLM`, transparente al orquestador |
| `rounds.jsonl` | Una línea por ronda: mutante usado, acciones de reparación, recién muertos, MS | La trayectoria del bucle |
| `measurement.json` | `ms`, `ms_unfiltered`, veredicto **por mutante**, reporte de validez | La medición reportable |
| `loop_result.json` | Razón de parada, `loop_ms` (interno) y **`eval_ms`** (reportado) | Distingue las dos mediciones |
| `final_suite.java` | La suite completa renderizada | Inspección manual |
| `mutants/mutant_mNNN.java` | Cada mutante materializado | Trazabilidad |
| `*/measure/mNNN/mutant-verdict.json` | Veredicto + resultado crudo del arnés por mutante | Evidencia por-mutante |
| `critic_audit.md` *(solo C)* | Cada intervención con su dimensión, el texto del crítico y qué hizo el tronco | **Inspección manual de validez de constructo** (rúbrica S/V/M) |

### 7.2 Artefactos agregados

| Archivo | Contenido |
|---|---|
| `out/f7_grid_ledger[_<modelo>].json` | Estado de cada celda: `rc`, minutos, timestamp, colas de stdout/stderr. **Escritura atómica** (temp + rename) |
| `out/f7_analysis_<modelo>.json` | Tablas del informe: MS por sujeto y condición con su `n`, complementariedad B↔C, medias |
| `out/f7_screening.json` | Resultado del cribado etapa 2 |
| `out/d4j_subjects/provision_manifest.json` | Tag y **commit SHA resuelto** de cada proyecto |

### 7.3 Métrica principal

```
                          |killed|
      MS  =  ─────────────────────────────────
              |killed| + |survived|
```

`PROBLEMATIC` (mutantes que lanzan excepción sin que ninguna aserción falle) queda **fuera del denominador**, y `STILLBORN` (no compila) nunca llega a medirse. Consecuencia práctica al leer resultados: **el denominador no es constante entre condiciones**, así que dos MS de la misma tabla pueden ser fracciones de totales distintos. Por eso los informes reportan también muertos absolutos y el `n` de cada figura.

---

## 8. Patrones de diseño

Los que efectivamente estructuran el código, con el problema que cada uno resuelve.

| Patrón | Dónde | Qué resuelve |
|---|---|---|
| **Núcleo funcional / cáscara imperativa** | `should_stop`, `decide_action`, `partition`, helpers de texto son puros; los efectos viven en `run_*.py` | Permite probar toda la lógica de decisión en el host, sin Docker ni modelo |
| **Fachada + inyección por entorno** | `llm.make_llm()` | La elección de modelo nunca toca la lógica; cambiar de modelo es una variable de entorno |
| **Decorador transparente** | `LoggingLLM` envuelve cualquier `LLM` | Registra *todas* las llamadas —incluidos los reintentos de compilación, que antes no se persistían— sin que el orquestador sepa que existe logging |
| **Dobles de prueba escalonados** | `FixtureLLM` (una respuesta) → `ScriptedLLM` (por ronda, ruteada por substring) → `ScriptedCritic` (por orden de llamada) | Cada compuerta usa el doble más simple que aún ejerce el mecanismo; F0–F4 son hermético y offline |
| **Transacción con git** | `Workspace.commit()` / `reset()` | Medir N mutantes en secuencia sin contaminación; heredado del patrón de ChatTester |
| **Objeto de valor congelado** | `signal_set.json`, `subjects_f7.json` | Regenerar el instrumento a mitad de experimento invalidaría la comparación entre rondas y sujetos |
| **Fuente única de verdad** | `AssertionKinds` compartido por splitter y repairer | Los dos recorren el mismo método por separado; si discreparan sobre qué es una aserción, el plan de reparación apuntaría al índice equivocado |
| **Ledger idempotente + reanudación** | `run_grid.py` | 15 h de cómputo desatendido deben sobrevivir a una hibernación; el escritorio atómico evita el ledger corrupto |
| **Degradación visible** | `compile_error` persistido, `CRITIC_PARSE_ERROR`, `NOTHING_MEASURABLE`, `ms_unfiltered` | Un fallo debe aparecer como fallo, no como un número plausible. Varios bugs reales fueron “resultados que se veían normales” |
| **Barrera arquitectónica verificada** | `critic_agent.py` + test sobre el AST de imports | El aislamiento de C es una propiedad comprobable, no una promesa de redacción del prompt |
| **Aplanado conservador** | `AssertionSplitter.flatten()` | Desciende a bloques simples y al bloque propio de un `try`, **no** a `catch`/`finally`/`if`/bucles: sacar una aserción de ahí cambiaría lo que afirma |

---

## 9. Cómo replicar

### 9.1 Requisitos

- Linux (por `network_mode: host`), Docker + Compose
- ~10 GB de disco (imagen + caché `.m2` + artefactos)
- Ollama nativo con los modelos descargados, **o** `LLM_PROVIDER=fixture` para todo lo determinista
- Para F7: un checkout de Defects4J con `project_repos/` poblado (solo se usan sus repos git). Exportar `D4J_HOME` apuntando a ese checkout

### 9.2 Puesta en marcha

```bash
# 1. Reconstruir los árboles de terceros (no se versionan) — ver THIRD_PARTY.md
#    ChatTester/ y MuTAP/ en la raíz del repo.

# 2. Configuración local
cp docker/.env.example docker/.env      # ajustar LLM_MODEL / LLM_BASE_URL

# 3. Construir la imagen (compila javatools.jar dentro)
docker compose -f docker/docker-compose.yml build

# 4. Calentar la caché Maven y probar una línea base verde
#    ⚠ ÚNICO paso que necesita red hacia Maven Central
docker compose -f docker/docker-compose.yml run --rm runner bootstrap Zappos_zappos-json
```

### 9.3 Verificar que la replicación está sana

Antes de gastar horas de cómputo. Cada compuerta imprime su conteo de checks.

```bash
R="docker compose -f docker/docker-compose.yml run --rm runner"

$R unit               # lógica pura, host, sin Maven ni red
$R gate-f1            # arnés   → GATE-F1 PASS (10/10)
$R gate-f2            # mutantes → 8/8
$R gate-f3            # reparación → 10/10
$R gate-f4            # bucle → 10/10
$R gate-f6-critic     # condición C + filtro de A → 24/24
$R gate-f7-partition  # partición disjunta → 13/13

$R llm-check          # conectividad real con el modelo (hace red)
```

Si las siete pasan, el sistema es funcionalmente equivalente al que produjo los informes.

### 9.4 Una corrida individual

```bash
docker compose -f docker/docker-compose.yml run --rm \
  -e LLM_PROVIDER=local -e LLM_MODEL=qwen2.5-coder:14b \
  -e MUTAP_SUBJECT=Zappos_zappos-json -e MUTAP_CLASS=Strings -e MUTAP_METHOD=isNumber \
  -e MUTAP_PARTITION_SEED=20260728 \
  runner run-f4-real          # B   (run-a-real → A, run-c-real → C)
```

### 9.5 La rejilla completa de F7

```bash
# 1. Provisionar los sujetos.  ⚠ DESDE EL HOST, no dentro del contenedor:
#    los repos bare pertenecen al usuario del host y git los rechaza por
#    "dubious ownership" desde el contenedor (que corre como root). Sus rutas
#    por defecto son las del contenedor, así que desde el host hay que darle
#    ambas explícitamente:
MUTAP_D4J_REPOS="$D4J_HOME/project_repos" \
MUTAP_D4J_DEST="$PWD/out/d4j_subjects" \
  python3 -m mutap_java.d4j_provision

# 2. Lanzar la rejilla: 15 sujetos × 3 condiciones × 3 reps = 135 celdas (~15 h)
docker compose -f docker/docker-compose.yml run -d --name f7-grid \
  -e LLM_MODEL=qwen2.5-coder:14b -e MUTAP_PARTITION_SEED=20260728 \
  runner f7-grid

# 3. Monitorear desde el host (solo lectura, seguro en cualquier momento)
./progreso.sh          # una vez
./progreso.sh -w       # refresco cada 60 s

# 4. Reducir a las tablas del informe
docker compose -f docker/docker-compose.yml run --rm runner f7-analyze
```

La rejilla es **reanudable**: si se interrumpe (incluida una hibernación de la máquina), volver a lanzar el mismo comando salta lo ya completado. `brazo.sh` envuelve este ciclo con `start`/`pause`/`retry-failed`/`log`.

---

## 10. Trampas de replicación

Cada una costó tiempo real de depuración. Es la sección que conviene leer antes de escribir código.

**① Docker Compose reenvía una variable no definida como cadena VACÍA, no como ausente.**
`os.environ.get("MUTAP_PARTITION_SEED", "20260728")` devuelve `""`, no el default. Este bug estuvo a punto de correr las 135 celdas **sin partición**, con resultados que se habrían visto completamente normales. El patrón correcto en todo el código es `os.environ.get(k) or default`. Además, Compose solo reenvía las variables **listadas en `environment:`** — exportarlas en el shell no basta; hay que usar `-e` o `docker/.env`.

**② El locale inglés es funcional, no cosmético.** Los parsers de Maven y Surefire matchean literales en inglés (`COMPILATION ERROR`, `expected:<...> but was:<...>`). La imagen fija `LANG`, `LC_ALL` y `JAVA_TOOL_OPTIONS`. En scripts de auditoría del host hay que forzar `LC_ALL=C`: con locale español, `sort -u` colaciona como iguales cadenas ASCII distintas.

**③ JDK 8 es obligatorio.** Los sujetos declaran source 1.6/1.8 y un JDK moderno los rechaza. Fijado en la imagen.

**④ La suite inyectada debe ser la única fuente de test.** `-Dtest=<Clase>` restringe la *ejecución*, no la *compilación*: si el sujeto trae sus propias pruebas, `mvn test-compile` las arrastra. Por eso `sandbox.open_subject` borra `src/test/java` de la copia efímera. En los sujetos de ChatTester ese directorio ya venía vacío y el requisito se cumplía por casualidad; los de F7 traen suites completas (174 archivos solo en commons-lang).

**⑤ Los directorios de corrida NO están namespaced por modelo.** Una corrida de deepseek aterriza junto a las de qwen en `out/f4-real/<Clase>_<método>/`. Lo único que las distingue es el campo `llm_model` de `meta.json`, y `analyze_grid.py` filtra por él. Los *ledgers* sí están namespaced. Ignorar esto promedia dos modelos en una sola cifra.

**⑥ No editar el ledger mientras el contenedor corre.** El driver mantiene el ledger completo en memoria y lo reescribe tras cada celda, así que cualquier edición hecha por debajo se pierde en el siguiente guardado. `brazo.sh retry-failed` se niega a ejecutarse si el contenedor está vivo.

**⑦ El chequeo previo del LLM existe por una razón.** Si Ollama está caído, cada celda falla y queda registrada como fallo *experimental*, indistinguible de uno real. `run_grid.py` hace una llamada trivial antes de tocar la primera celda y se niega a arrancar (`rc=3`) si no hay respuesta.

**⑧ La convención de salida del modelo interactúa con el diseño de las condiciones.** `qwen2.5-coder` responde con un método `@Test` suelto; `deepseek-coder-v2` responde con una clase de prueba completa. Esa asimetría —invisible con un solo modelo— produjo cuatro defectos distintos del arnés, y uno de ellos le daba de facto a la condición A un tratamiento diferente según el modelo. Si se agrega un tercer modelo, **verificar primero su convención de salida** con `llm-check` y una corrida individual antes de lanzar una rejilla.

**⑨ REWRITE solo reconstruye literales escalares** (booleano, entero, char, String). Un `assertEquals` cuyo valor esperado sea una variable local, una expresión o un arreglo se clasifica `EQUALS_NONLITERAL` y se **descarta**. Si todas las aserciones de la ronda 0 caen así, el bucle aborta con `round 0 produced no usable IUT`. Es una frontera conocida de la v1, documentada en [INFORME_ESCALA_F7.md §4](INFORME_ESCALA_F7.md), no un bug — pero explica por qué ciertos métodos (`byte[] → byte[]`, aritmética de bits) no son medibles con este arnés.

**⑩ La salida estructurada no es reproducible entre cargas del modelo.** La ruta con `format` de Ollama diverge entre descargas del modelo; la de texto plano no. Aislado con control de una sola variable en F6. Consecuencia: **la condición C exige ≥3 repeticiones**, y sus cifras deben leerse como rango, no como valor puntual.

---

## 11. Mapa rápido: “quiero cambiar X”

| Objetivo | Dónde tocar | Cuidado |
|---|---|---|
| Otro modelo LLM | `docker/.env` — nada de código | Verificar convención de salida (trampa ⑧) |
| Otro proveedor (OpenAI/Anthropic) | Implementar el adaptador en `llm.py` y registrarlo en `make_llm()` | Debe satisfacer `LLM`; para condición C también `StructuredLLM` |
| Nuevos operadores de mutación | `FocalMethodMutator.discoverSites()` | Invalida todo conjunto-señal congelado previo |
| Nueva acción de reparación | `model.RepairAction`, `behavior_repair.decide_action`, `AssertionRepairer` | `AssertionKinds` debe seguir siendo fuente única de verdad |
| Otros sujetos | `subject_survey.py` → `subject_screen.py` → nuevo `subjects_*.json` | **Nunca** re-derivar el set a mitad de experimento |
| Cambiar la proporción de la partición | `partition.partition(eval_fraction=…)` | Cambia el significado de toda cifra ya reportada |
| Añadir una condición D | Nuevo `run_d.py` + su bucle; **reutilizar el tronco, no reimplementarlo** | Si el tronco diverge, se pierde la variable única |

---

*Documento escrito el 2026-07-31 leyendo el código fuente en su estado final (F0–F7 cerradas). Todas las rutas, nombres de módulo, comandos, variables de entorno y conteos de compuertas se verificaron contra el árbol real; los conteos de `GATE-F6-CRITIC` (24/24) y `GATE-F7-PARTITION` (13/13) se confirmaron ejecutándolos contra Maven real ese mismo día.*
