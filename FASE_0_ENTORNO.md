# Fase 0 — Entorno reproducible: plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §12 (fila F0). Este documento **planifica** F0 y **resuelve las inquietudes de implementación** antes de escribir un solo Dockerfile o pipeline. No ejecuta nada todavía: al final se listan los archivos concretos a materializar como paso de ejecución.

**Compuerta de salida de F0** (del plan): `mvn test` verde en un sujeto prístino dentro del contenedor, y una llamada del LLM (o su doble de fixtures) devuelve un método Java parseable.

---

## 1. Directrices del usuario → decisiones tomadas

| Directriz | Decisión |
|---|---|
| Entorno dockerizado y reproducible; volúmenes/redes/compose válidos | **Imagen única** (orquestador + JDK 8 + Maven + herramientas JavaParser) como núcleo; **docker-compose** como envoltorio que transporta entorno, volúmenes y locale, con un *placeholder* de servicio LLM en red compartida para el futuro. Multi-contenedor real no se justifica hoy (§3.1). |
| Estrategia git ética respetando derechos de autor, pero con repo propio | **Separación estricta desde el inicio**: repo con *solo nuestro código*; MuTAP/ChatTester/sujetos/PDFs fuera del control de versiones, reconstruibles vía manifiesto. Local ahora, migrable a público sin reescribir historial (§4). |
| El experimento se trabaja en inglés | Inglés es **load-bearing**, no cosmético: locale `en_US.UTF-8` + `JAVA_TOOL_OPTIONS` en inglés (el parser de Maven de ChatTester depende de literales en inglés). Prompts, código, artefactos de runtime y mensajes de commit en inglés; los informes de investigación quedan en español (§3.5, §4.6). |
| El LLM se decide más adelante (obsolescencia) | **Fachada con inyección por variables de entorno** + adaptador por proveedor + un **LLM de fixtures** determinista para construir y verificar todo el arnés sin modelo real (§5). |

---

## 2. Hechos del entorno que fuerzan el diseño (verificados 2026-07-15)

| Hecho | Consecuencia |
|---|---|
| Host: solo **JDK 25**, **sin Maven** | El contenedor aporta toda la toolchain; el host no se toca |
| jInstagram compila con `source/target = 1.6`; Zappos **no declara** compiler-plugin (default super-pom antiguo) | **JDK 8** obligatorio como JVM de compilación/ejecución (JDK 25 rechaza source < 7) |
| `src/test/java` **vacío** en Zappos y jInstagram prístinos (los tests EvoSuite están en los dirs hermanos `_evosuite-tests`) | Nuestro test plano será la **única** fuente de test → `mvn test-compile` no colisiona con EvoSuite (**disuelve el riesgo R4**) |
| `evosuite-standalone-runtime` declarado como dependencia `test` en los poms | Aunque nuestro test no lo use, Maven lo resuelve en la fase test → debe estar en `.m2` (verificar en el warm-up que descarga; artefactos EvoSuite a veces no están en Central) |
| `Repos/*` **no son repos git** | El sandbox transaccional exige `git init` por sujeto (independiente de nuestro repo, §4.5) |
| **MuTAP y ChatTester sin LICENSE** (ni mención en README) → *all rights reserved* | Su fuente **no se redistribuye**; se referencia por manifiesto (§4) |
| Sujetos permisivos: Zappos **Apache-2.0**, jInstagram **MIT**, tabula **MIT**, con `<scm>` a GitHub en el pom | Reconstruibles desde upstream; atribuibles en NOTICE |
| `Java_Analyzer` tiene `pom.xml` + JavaParser 3.24.7 vendorizado; `.class` precompilados de origen desconocido | **Recompilar limpio en la imagen** (no confiar en `.class` ajenos); sirve de plantilla y build para nuestras herramientas nuevas |
| ChatTester ejecuta las tools Java con `java -cp ... Clase args` | En **JDK 8 no existe** `java Fichero.java` (single-file source, JDK 11+) → nuestras tools **deben compilarse a `.class`** en el build (§6.1) |
| RepoData trae rutas absolutas `/Users/zhi/...` y el parser filtra por el literal `"Prompt2Testing"` | Re-basar rutas y parametrizar el literal al integrar (§6.3-6.4) |

---

## 3. Estrategia de contenerización

### 3.1 Topología: imagen única + compose como envoltorio

El experimento es *un orquestador Python que invoca una toolchain Java/Maven local y hace llamadas HTTP a un LLM remoto*. No hay base de datos ni servicio web: **no hay una segunda pieza que containerizar hoy**. Un multi-contenedor sería complejidad sin función.

Se adopta **una imagen** con todo el runtime, y **`docker-compose.yml`** como capa de orquestación porque aporta valor real aun con un solo servicio: fija variables de entorno (locale, JVM, `LLM_*`), monta volúmenes con nombres estables, y deja **un segundo servicio `llm` comentado en una red de usuario** para el día en que se quiera un modelo local (Ollama/vLLM/proxy LiteLLM). Así se honran las utilidades que interesan (volúmenes, redes, compose) sin sobre-ingeniería, y el "LLM diferido" encaja como servicio enchufable a futuro.

```
┌─────────────────────── docker-compose (red: mutap-net) ───────────────────────┐
│                                                                                │
│  service: runner  (imagen única)                     [service: llm]  (futuro)  │
│  ┌──────────────────────────────────────┐            ┌───────────────────┐     │
│  │ Python orquestador                    │  HTTP      │ Ollama / vLLM /   │     │
│  │ JDK 8 (Temurin) + Maven               │ ─ ─ ─ ─ ▶ │ LiteLLM proxy     │     │
│  │ tools JavaParser compiladas (.class)  │  (o API    └───────────────────┘     │
│  │ subjects copiados a /work (efímero)   │   remota)                            │
│  └──────────────────────────────────────┘                                      │
│     volúmenes: m2-cache(named) · ./out(bind) · ./src(bind ro) · subjects(ro)   │
└────────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Imagen base y toolchain

- **Base:** imagen Temurin 8 (`eclipse-temurin:8-jdk-jammy`) **pineada por digest** en el build final. Sobre ella se instala Maven (tarball de versión fija, p.ej. 3.9.x, verificando checksum → más reproducible que depender de un tag combinado maven+temurin) y `python3`+`pip`. Alternativa de conveniencia: `maven:3.9-eclipse-temurin-8` si el tag existe; en cualquier caso **se pinea por digest**.
- **Maven 3.9 corre sobre JDK 8** (requisito mínimo JDK 8) → una sola JVM sirve para Maven, para compilar los sujetos, y para ejecutar las tools JavaParser (3.24.7 corre en JDK 8 y parsea sintaxis hasta ~Java 17, más que suficiente para sujetos Java 6/8).
- **Compilación de las tools Java en el build:** `mvn -f Java_Analyzer/pom.xml compile` (recompila `PublicInfo_collection`, `ExtractClassFromOverride`) **y** nuestras nuevas (`FocalMethodMutator`, `AssertionSplitter`) añadidas al mismo módulo. Quedan como `.class` en la imagen → invocables con `java -cp` como ya hace ChatTester. Esto resuelve el hecho "JDK 8 no hace `java Fichero.java`".
- **Python:** dependencias mínimas del arnés reutilizado (`pandas`, `tqdm`, `beautifulsoup4`, `lxml`, `tiktoken`) + el SDK del LLM elegido (diferido; el de fixtures no necesita ninguno) en un `requirements.txt` con versiones pineadas.

### 3.3 Volúmenes

| Volumen | Tipo | Propósito |
|---|---|---|
| `~/.m2` | **named volume** (`m2-cache`) | Cache de dependencias Maven; se calienta una vez (§3.6), persiste entre corridas, acelera y aísla de caídas de Central |
| `./out` (host) → `/work/out` | **bind mount** | Artefactos del experimento (`signal_set.json`, `rounds.jsonl`, `repairs.jsonl`, `RepairProcess/`, tests generados) sobreviven al contenedor y son versionables en NUESTRO repo |
| `./` código nuestro → `/opt/mutap` | **bind mount (ro en CI, rw en dev)** | Edición en vivo del orquestador/tools durante desarrollo |
| subjects (`ChatTester/Repos`, `MuTAP/…`, `RepoData`) | **bind mount read-only** | Material de terceros; el contenedor lo **copia** a `/work` al arrancar (workspace efímero) para que el churn del sandbox git **no toque el host** y quede prístino |

Patrón de workspace efímero: al arrancar una corrida, `cp` del sujeto necesario a `/work/Repos/<subject>`, `git init && git add && git commit` allí, se opera, y al terminar se descarta el `/work`. El host permanece intacto; la reproducibilidad de *qué* sujeto se usa la da el manifiesto (§4.3), no el estado mutable.

### 3.4 Red

Irrelevante hoy salvo para dos flujos de salida: (a) Maven Central durante el warm-up, (b) la API del LLM. Tras el warm-up se corre **offline** (`mvn -o`) para aislar la medición de la red. La red de usuario `mutap-net` en compose solo cobra sentido cuando se añada el servicio `llm` local; se deja declarada y documentada.

### 3.5 Locale / inglés (load-bearing)

En la imagen y en compose:
```
ENV LANG=en_US.UTF-8  LC_ALL=en_US.UTF-8
ENV JAVA_TOOL_OPTIONS="-Duser.language=en -Duser.country=US"
```
`locale-gen en_US.UTF-8` en el build. Razón: el `CompileInfo`/`TestINFO` de ChatTester detecta errores por literales ingleses (`"cannot find symbol"`, `"BUILD SUCCESS"`, `"error:"`); con locale español el pipeline **falla en silencio** (compila, no reconoce el error, asume éxito). Nuestros prompts e instrucciones ya son en inglés (heredan las plantillas MuTAP/ChatTester).

### 3.6 Warm-up de dependencias y modo offline (reproducibilidad)

Capa de build (o script `bootstrap.sh` de primer arranque) que, por cada sujeto:
1. `mvn -f <subject>/pom.xml dependency:go-offline test-compile` → puebla `m2-cache`, **confirma que `evosuite-standalone-runtime` y demás resuelven** (riesgo conocido: artefactos EvoSuite pueden no estar en Central; si falla, se documenta el repo alternativo o se cachea el jar manualmente).
2. `mvn -o test` sobre el sujeto prístino → **línea base verde** (compuerta de F0) y prueba de que el offline funciona.

Reproducibilidad = imagen pineada por digest + Maven de versión fija + `.m2` calentado + manifiesto de sujetos con SHA. No se persiguen números idénticos (imposible con LLM), sino que *el arnés se comporta igual en cualquier máquina*.

### 3.7 Archivos que crea F0 (a materializar en la ejecución)

```
docker/
  Dockerfile               # Temurin8 + Maven + Python + build de tools Java + locale
  docker-compose.yml       # service runner (+ llm comentado), volúmenes, env, red
  bootstrap.sh             # warm-up .m2 + baseline verde por sujeto
  entrypoint.sh            # copia sujeto→/work, git init sandbox, lanza orquestador
requirements.txt           # deps Python pineadas
.dockerignore              # excluye out/, .git, PDFs, .m2 local
```

---

## 4. Estrategia git y de copyright (postura: local ahora, estricta desde el inicio)

Elección del usuario: **local por ahora, decidir hosting después**, con separación estricta desde el inicio para que migrar a público sea trivial y sin reescritura de historial.

### 4.1 Hechos de licencias

| Artefacto | Licencia | Postura |
|---|---|---|
| MuTAP (código) | **Ninguna** → all rights reserved | No versionar; referenciar por URL+SHA |
| ChatTester (código) | **Ninguna** → all rights reserved | No versionar; referenciar por URL+SHA |
| Papers `grupo_1_*.pdf` | Copyright arXiv/editor | Nunca versionar (`.gitignore`) |
| Zappos json | Apache-2.0 | No versionar; reconstruible + atribuir en NOTICE |
| jInstagram | MIT | ídem |
| tabula-java | MIT | ídem |
| Nuestro código, informes, plan | Nuestro copyright | **Sí** versionar |

### 4.2 Qué se versiona y qué no

**Repo nuestro (`git init -b main` en la raíz del experimento) contiene solo:**
- `mutap_java/` (orquestador, behavior_repair, mutation_score, prompts, LLM facade + fixtures)
- código fuente de las tools Java nuevas (`FocalMethodMutator.java`, `AssertionSplitter.java`) — **nuestro**, no las de ChatTester
- `docker/`, `requirements.txt`, `README.md`
- `PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md`, `FASE_0_ENTORNO.md`, y los dos informes en `docs/`
- `THIRD_PARTY.md` (manifiesto §4.3) y `NOTICE`
- `out/` **ignorado** salvo un `out/.gitkeep`; los resultados concretos de una corrida se commitean selectivamente si se quiere dejar evidencia (JSONL pequeños, sí; tests generados, opcional)

**Hecho decisivo descubierto al ejecutar F0:** `MuTAP/` y `ChatTester/` **son repos git embebidos** (tienen su propio `.git` en la raíz: MuTAP@`57c38c0`, ChatTester@`af8ea1c`). Git externo **no puede rastrear archivos que viven dentro de un repo embebido**, así que el idiom original de "ignorar el árbol pero un-ignorar el informe en su sitio" **no funciona**. Por eso los dos informes se **mueven a `docs/`** (con sus enlaces a código re-basados a `../ChatTester/…`), y los árboles de terceros se ignoran **completos**. Ventaja colateral: los `.git` embebidos dieron los SHA reales para el manifiesto.

**`.gitignore` (real):**
```
MuTAP/            # repo embebido de terceros — reconstruible por manifiesto
ChatTester/       # repo embebido de terceros — reconstruible por manifiesto
*.pdf             # papers con copyright
work/             # workspace efímero del contenedor
out/*             # resultados; !out/.gitkeep
!out/.gitkeep
.m2/  **/__pycache__/  *.pyc  **/target/  *.class  .idea/  .vscode/
```
Nota: las tools Java nuevas **no** viven dentro de `ChatTester/Java_Analyzer/` (quedaría ignorado y mezclado con terceros). Viven en `mutap_java/java_tools/` en nuestro repo, y el build las compila contra el jar de JavaParser (que se descarga por Maven, Apache-2.0/LGPL — no se re-hostea).

### 4.3 Manifiesto de reconstrucción — `THIRD_PARTY.md`

Tabla que hace el árbol de terceros **reconstruible** sin redistribuirlo:

| Componente | Origen | Ref fijada | Licencia | Uso |
|---|---|---|---|---|
| MuTAP | github.com/ExpertiseModel/MuTAP | `<commit SHA>` | sin licencia (referencia académica) | fuente de la lógica algorítmica |
| ChatTester | github.com/FudanSELab/ChatTester | `<commit SHA>` | sin licencia (referencia académica) | arnés Java reutilizado |
| Zappos json | github.com/Zappos/zappos-json | `<SHA que casa con RepoData>` | Apache-2.0 | sujeto |
| jInstagram | github.com/sachin-handiekar/jInstagram | `<SHA>` | MIT | sujeto |
| tabula-java | github.com/tabulapdf/tabula-java | `<SHA>` | MIT | sujeto de reserva |

Matiz de reproducibilidad: `RepoData/*.json` fue extraído de las versiones **empaquetadas** (rutas `/Users/zhi/...`), que pueden no coincidir con el HEAD upstream actual. Por eso el material empaquetado se conserva **localmente** como working material (ignorado), y el manifiesto fija el SHA que *casa con RepoData* cuando sea determinable; si no lo es, se documenta que la fuente de verdad es el snapshot local y se archiva aparte (fuera del repo, p.ej. release/tarball interno).

### 4.4 NOTICE / atribución

`NOTICE` acredita: MuTAP (Dakhel et al., arXiv:2308.16557), ChatTester (Yuan et al., arXiv:2305.04207), y las tres licencias de sujetos con su copyright. Se genera aunque el repo sea local: es la pieza que vuelve segura la eventual publicación.

### 4.5 El sandbox git de los sujetos ≠ nuestro repo

Dos contextos git **independientes y sin relación**:
1. **Nuestro repo** (raíz del experimento) — versiona nuestro código.
2. **Sandbox por sujeto** — `git init` efímero dentro de `/work/Repos/<subject>` del contenedor, usado solo como punto de reset transaccional (`commit` antes, `restore + clean -fd` después de cada inyección de test / swap de mutante). Vive en el workspace efímero, nunca se publica, y como `ChatTester/`/`work/` están en `.gitignore`, jamás se anida en nuestro repo.

Alternativa más ligera evaluada (dado que el contenedor ya es efímero): reemplazar el sandbox git por **snapshot-y-restaurar-por-copia** del único archivo focal en nuestro bucle de swap de mutantes (§6.2 del plan), reservando el git solo donde reusamos el `try/finally` de ChatTester verbatim. Se decide en F2 según cuánto código de ChatTester se reuse sin tocar; por defecto, `git init` para mantener trivial la reutilización.

### 4.6 Idioma

- **Código, identificadores, prompts, artefactos de runtime, mensajes de commit, NOTICE, THIRD_PARTY:** inglés (convención + requisito técnico del locale).
- **Informes de investigación y este plan:** español (narrativa para el usuario). Conviven sin fricción: los `.md` de investigación en `docs/` en español; todo lo ejecutable/publicable, en inglés.

---

## 5. LLM diferido: fachada + fixtures

El punto único de contacto (la clase `Unit` de ChatTester, hoy duplicada y con `if "gpt-3.5" in model_path` esparcido) se refactoriza a una **fachada limpia**:

```
class LLM(Protocol):
    def complete(self, system: str, user: str) -> str: ...

# adaptadores intercambiables, elegidos por env:
#   LLM_PROVIDER = openai | anthropic | local | fixture
#   LLM_MODEL, LLM_BASE_URL, LLM_API_KEY, LLM_TEMPERATURE=0
```

- **Cero IDs de modelo en la lógica.** El proveedor concreto se resuelve por configuración; cambiar de modelo por obsolescencia = cambiar variables de entorno, no código. La decisión de *qué* modelo se posterga sin bloquear nada.
- **`FixtureLLM` (clave para F0/F1):** devuelve métodos de test Java canónicos desde ficheros de `fixtures/` según el hash del prompt. Permite construir y verificar **todo el arnés** (Maven, Surefire, mutación, behavior repair, bucle) de forma **determinista y sin coste**, antes de conectar ningún modelo real. Formaliza el "test escrito a mano" que F1 pedía y habilita CI.
- **Metadatos por corrida:** cada `run` registra `provider/model/params/fecha` en `out/<run>/meta.json`. Como los modelos cambiarán, la reproducibilidad es de *hallazgos* (los 3 patrones), no de *números* — coherente con la filosofía del proyecto.
- Migración del SDK: se conserva `return_code()` como fallback de parseo, pero se prefiere **salida estructurada** cuando el proveedor la soporte (elimina la parte más frágil del original). El adaptador `fixture` no parsea: entrega el código directo.

---

## 6. Inquietudes de implementación resueltas

| # | Inquietud (descubierta en el código) | Resolución en F0 |
|---|---|---|
| I1 | JDK 8 no ejecuta `java Fichero.java`; ChatTester invoca tools con `java -cp Clase` | Compilar `Java_Analyzer` + nuestras tools a `.class` en el build (`mvn compile`); invocar por classpath |
| I2 | `mvn test-compile` podría chocar con los tests EvoSuite | **No aplica**: `src/test` prístino vacío; nuestro test plano es la única fuente. Confirmado |
| I3 | `evosuite-standalone-runtime` (scope test) **no está en Maven Central** → bloquea toda la resolución de dependencias | **Confirmado y resuelto en la ejecución.** Como usamos shell JUnit plano y `src/test` está vacío, no necesitamos EvoSuite: `docker/strip_evosuite.py` (namespace-aware, lxml) elimina la dependencia/plugin EvoSuite de la copia **sandbox** del pom antes de compilar. junit4 sí resuelve de Central. El pom del host queda intacto |
| I4 | RepoData con rutas absolutas `/Users/zhi/...` | Re-basar a rutas locales al cargar el JSON (solo se usan como nombre de archivo + clave relativa) |
| I5 | `Compile_Test_INFO` filtra por el literal `"Prompt2Testing"` en rutas | Parametrizar el literal (o garantizar que las rutas de trabajo lo contengan); se decide al integrar en F1 |
| I6 | `subprocess.run` de Maven sin `timeout` | Añadir `timeout≈120s` (Maven es lento; MuTAP usaba 10s para Python) en la extracción del ejecutor |
| I7 | Host sin Maven ni JDK 8 | El contenedor los aporta; el host solo necesita Docker |
| I8 | `.class` precompilados de origen desconocido en Java_Analyzer | Ignorarlos y recompilar limpio en la imagen |

---

## 7. Checklist de compuertas de F0

- [x] Imagen construye (Temurin 8 + Maven 3.9.9 + Python + locale en_US). *Pendiente menor:* pinear base por digest antes de publicar (TODO en el Dockerfile)
- [~] Compilación de tools Java a `.class` e invocación por `java -cp` — **diferido a F2/F4**: F0 no necesita ninguna tool Java (las tools nuevas se escriben en esas fases); la toolchain quedó probada compilando el sujeto
- [x] `m2-cache` calentado; dependencias resuelven tras neutralizar EvoSuite (no está en Central) vía `strip_evosuite.py`
- [x] `mvn -o test` **verde** en Zappos dentro del contenedor **(compuerta principal)** → `BASELINE OK`
- [x] `FixtureLLM.complete()` devuelve un método Java estructuralmente válido (compuerta 2, `GATE-LLM OK`). *Nota:* el parseo con `AssertionSplitter` se validará en F2 cuando exista; F0 usa chequeo estructural
- [x] Repo nuestro inicializado (`main`, commit `51f0612`) con `.gitignore`/`.dockerignore` estrictos; `THIRD_PARTY.md` + `NOTICE` presentes; `git status` no muestra terceros ni PDFs
- [x] Sandbox efímero en `/work` sin tocar el host (verificado: pom del host intacto, `work/` inexistente en host)

**Resultado F0: compuertas principales superadas.** El entorno reproducible funciona end-to-end (build → baseline verde → doble LLM determinista). Quedan como pulido no bloqueante: pinear la imagen por digest y (en F2) el pin de checksum de Maven.

---

## 8. Próximo paso (ejecución de F0)

Con el plan aprobado, la ejecución produce en orden: (1) mover informes a `docs/` + `git init` + `.gitignore`/`NOTICE`/`THIRD_PARTY.md`; (2) `docker/Dockerfile` + `requirements.txt`; (3) `bootstrap.sh` de warm-up + baseline; (4) `docker-compose.yml` + `entrypoint.sh`; (5) `mutap_java/llm.py` con `FixtureLLM`; (6) correr las dos compuertas. Nada de esto invoca un LLM real ni escribe en los árboles de terceros.

---

*F0 planificada a partir de verificación directa del entorno (JDK/Maven del host, poms y `src/test` de los sujetos, licencias, estado git) el 2026-07-15. Decisión de hosting: local con separación estricta.*
