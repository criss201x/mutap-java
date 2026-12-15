# Entorno de ejecución

Versiones de todo lo que intervino en las corridas publicadas en
[datos/](../datos/). Cada valor indica de dónde sale: unos se leyeron de los
artefactos de corrida, otros del servidor de modelos o del repositorio, y los
demás se midieron en la máquina. Las rejillas se ejecutaron entre el 2026-07-29
y el 2026-07-31. Los valores medidos después se marcan como tales.

## Modelos de lenguaje

| | Modelo principal | Brazo de generalización |
|---|---|---|
| Etiqueta de Ollama | `qwen2.5-coder:14b` | `deepseek-coder-v2:16b` |
| Id del manifiesto | `9ec8897f747e` | `63fb193b3a9b` |
| Parámetros | 14,8 mil millones (denso) | 15,7 mil millones (mezcla de expertos) |
| Cuantización | Q4_K_M, la de la etiqueta por defecto (9,0 GB) | Q4_0, la de la etiqueta por defecto (8,9 GB) |
| Fecha del manifiesto | 2026-07-08 | 2026-07-08 |
| Contexto usado | 4096 tokens | 4096 tokens |
| Contexto que admite el modelo | 32 768 | 163 840 |
| Reparto CPU/GPU | ≈ 46 % / 54 % | ≈ 46 % / 54 % |
| Celdas | 135 (15 sujetos × 3 condiciones × 3 repeticiones) | 45 (5 sujetos × 3 × 3) |

- **Fuente:** `ollama list`, `ollama show` y `ollama ps` sobre los manifiestos
  locales. Cada `meta.json` de [datos/](../datos/) registra la etiqueta en el
  campo `llm_model`.
- **Contexto.** El cliente no fija `num_ctx`
  ([mutap_java/llm.py](../mutap_java/llm.py)), así que el servidor asigna su
  valor por defecto según la memoria de la GPU, que en esta máquina es 4096. El
  prompt más largo de la rejilla principal tuvo 2429 tokens, según el
  `prompt_eval_count` del propio servidor, de modo que ninguno se truncó.
- **Reparto CPU/GPU.** Lo informa `ollama ps`. Se midió en 2026-11, con 1,35 GB
  de la GPU ocupados por otros procesos. No se registró durante las rejillas.
- **Decodificación.** Temperatura 0 en todas las llamadas. No se fija ninguna
  otra opción de muestreo ni la semilla del servidor. El crítico de C usa
  decodificación restringida con el parámetro `format` (esquema en
  [PROMPTS.md](PROMPTS.md)).
- **Reproducibilidad.** Para obtener los mismos pesos hay que usar el mismo id de
  manifiesto. Una etiqueta de Ollama puede apuntar a pesos distintos con el
  tiempo, así que el id es lo que identifica el modelo, no la etiqueta.

## Servidor de modelos

| | |
|---|---|
| Runtime | Ollama 0.31.2, nativo en el anfitrión (fuera del contenedor) |
| Variables del servidor | `OLLAMA_KEEP_ALIVE=5m`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_FLASH_ATTENTION=false` |
| Conexión | El contenedor usa `network_mode: host` y llega a `http://localhost:11434` |
| GPU | NVIDIA GeForce RTX 5060 de 8 GB (8151 MiB), controlador 595.112.07 |

## Contenedor del arnés

| Componente | Versión | Fuente |
|---|---|---|
| Imagen base | `eclipse-temurin:8-jdk-jammy` (Ubuntu 22.04) | [docker/Dockerfile](../docker/Dockerfile) |
| Java | Temurin 1.8.0_492-b09 | Propiedades `java.version` y `java.runtime.version` de los XML de Surefire en `datos/*/corridas/**/TEST-*.xml` |
| Maven | 3.9.9 | `ARG MAVEN_VERSION` del Dockerfile |
| Python | 3.10 (el de Ubuntu 22.04) | Imagen base |
| Dependencias de Python | pandas 2.2.3, tqdm 4.66.5, beautifulsoup4 4.12.3, lxml 5.3.0 | [requirements.txt](../requirements.txt) |
| JUnit de los sujetos | El que declara cada proyecto en su `pom.xml`. commons-cli 1.4 usa JUnit 4.12, que no incluye `assertThrows` | `pom.xml` de cada sujeto, en el commit fijado |

## Herramienta de mutación

| | |
|---|---|
| Mutador | `FocalMethodMutator`, propio del estudio, en [mutap_java/java_tools/](../mutap_java/java_tools/) |
| Versión registrada | `mutator_version: "v1"`, en cada `datos/mutantes/<Sujeto>.json` |
| Analizador | JavaParser 3.24.7 (y Gson 2.10.1), según el [pom.xml](../mutap_java/java_tools/pom.xml) |
| Operadores | ROR (relacional), LCR (conector lógico), COD (eliminación de condición), INC (incremento) |
| Filtrado | Se descartan los mutantes que no compilan (*stillborn*) y los duplicados. De 444 generados quedan 371 |
| Partición | `M_señal` / `M_eval`, estratificada por operador y línea, con semilla `20260728` ([mutap_java/partition.py](../mutap_java/partition.py)) |

No se usó PIT ni Major. El artículo los cita como referencia.

## Sistema operativo

| | |
|---|---|
| Kernel del anfitrión durante las rejillas | Linux 7.0.0-28-generic (propiedad `os.version` de Surefire, que dentro de un contenedor es el kernel del anfitrión) |
| Anfitrión al redactar este documento | Ubuntu 26.04.1 LTS, kernel 7.0.0-48-generic, Docker 29.10.2. Medido después de las rejillas: la versión de Docker de julio no quedó registrada |
| Sistema dentro del contenedor | Ubuntu 22.04 (jammy) |

## Código que produjo cada conjunto de datos

Los `meta.json` no registran el commit del arnés. La correspondencia que sigue
se reconstruyó cruzando las marcas de tiempo del ledger con el historial de git.

| Conjunto | Ventana (UTC) | Código |
|---|---|---|
| Rejilla qwen, las 117 celdas restantes (99 completadas y las 18 de commons-codec que no completaron) | 2026-07-29 01:40 → 07-29 23:35 | `0b2ccb5` |
| Rejilla qwen, las 18 corridas repetidas | 2026-07-29 23:58 → 07-30 01:55 | `6c64591`: las aserciones con valor esperado no literal se descartan en vez de interrumpir la corrida |
| Brazo DeepSeek, intento final | 2026-07-31 00:37 → 16:41 | Desde `4a394cc`. `f73170a` (14:02Z) solo toca el lanzador. `59c78e5` (16:10Z, corrección de `AssertionSplitter`) se confirmó durante el intento: las 11 últimas celdas terminaron después |

Los commits posteriores a la rejilla de qwen que tocan el núcleo (`c08aa5d`,
`a412680`, `562864d`, `a8ebe47`, `59c78e5`) se verificaron sin efecto sobre las
suites de qwen antes de aplicarse ([docs/INFORME_ESCALA_F7.md](INFORME_ESCALA_F7.md), §5).
Las plantillas de prompt no cambiaron en ningún momento ([PROMPTS.md](PROMPTS.md), §0).

## Procedencia de los sujetos

Los quince métodos se congelaron el 2026-07-29T01:23Z en
[mutap_java/subjects_f7.json](../mutap_java/subjects_f7.json) (commit `e7e5f3b`)
y se listan en [datos/sujetos_f7.csv](../datos/sujetos_f7.csv).

| Proyecto | Etiqueta | Commit |
|---|---|---|
| Apache Commons Lang 3.8.1 | `LANG_3_8_1` | `eb5b11a25c9e61f9b25a540682816ebb103b735c` |
| Apache Commons Codec 1.11 | `commons-codec-1.11` | `9ceef2231549e95f7868266f38b0c7e1a0a40ed4` |
| Apache Commons CLI 1.4 | `cli-1.4` | `f7153c3c10cc8060d3858a6a90d7ddccd0b3533e` |

Los repositorios se obtuvieron de los clones que trae Defects4J
(`project_repos/`), que se usó solo como fuente del código, no como marco de
ejecución ([mutap_java/d4j_provision.py](../mutap_java/d4j_provision.py)).
