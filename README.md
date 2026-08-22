# mutap-java

![Java](https://img.shields.io/badge/Java-8%20(Temurin)-orange)
![Python](https://img.shields.io/badge/python-3.10-blue)
![LLM](https://img.shields.io/badge/LLM-Ollama-black)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)

Artefacto de replicación del estudio:

> **Efecto de la señal de refinamiento en la calidad de oráculos de prueba
> generados por modelos de lenguaje de código abierto**
> *(Effect of Refinement Signals on Open-Source LLM Test Oracles)*
> — Cristian Leonardo Alape Ávila, XVI Congreso Internacional de Computación
> (CICOM 2026)

Este repositorio contiene el código fuente, el conjunto de sujetos congelado y
los datos de entrada y salida del experimento. Aquí se publican, además, los
materiales que el artículo delega expresamente en el repositorio: el diagrama
del diseño de ablación (§2.2.1), el listado completo de sujetos con el recuento
de mutantes antes y después del filtrado (§2.3.1) y el desglose por sujeto de la
composición de los conjuntos de mutantes detectados (§2.4.4).

---

## El experimento

La generación automática de pruebas con modelos de lenguaje produce con facilidad
código que compila y ejercita el programa, pero la calidad del **oráculo** —las
aserciones que deciden si el comportamiento es correcto— sigue siendo el cuello
de botella. Las técnicas de referencia guían el refinamiento con señales
mecánicas: mutantes supervivientes o errores de compilación. El estudio evalúa si
una señal **puramente semántica**, sin acceso alguno a información de ejecución,
alcanza resultados comparables, y a qué costo.

El diseño es una **ablación con tronco compartido**: tres condiciones que
comparten generador, reparación de compilación y anclaje al comportamiento
observado, y difieren únicamente en la señal que guía el fortalecimiento de las
aserciones —la variable independiente.

| Condición | Señal de refinamiento | Bucle |
|---|---|---|
| **A** | ninguna (línea base sin refinamiento) | una sola pasada |
| **B** | mutantes supervivientes inyectados en el prompt | iterativo |
| **C** | agente crítico semántico que nunca ve un mutante | iterativo |

<p align="center">
  <img src="fig/Figura_1.png" alt="Diseño de ablación con tronco compartido" width="620">
</p>

<p align="center">
  <em>Figura 1. Diseño de ablación: tronco compartido y la señal de refinamiento
  como única variable.</em>
</p>

El aislamiento de la señal semántica es una **propiedad estructural del código**,
no una convención de redacción del prompt: `critic_agent.py` no importa ningún
componente de mutación, ejecución ni reparación, y una prueba automatizada
verifica esa restricción sobre el árbol sintáctico del propio módulo. Cruzar la
barrera es una prueba en rojo, no un descuido de revisión.

---

## La partición señal / evaluación

El instrumento de mutación cumple dos funciones que deben separarse: es la señal
de refinamiento de B y el instrumento de medición de las tres condiciones. Si
ambas recaen sobre el mismo conjunto, B optimiza contra aquello con lo que
después se la evalúa. El conjunto congelado se particiona en dos subconjuntos
disjuntos, estratificados por operador de mutación y por línea del método focal:

- **`M_señal`** — único que B observa, y del que extrae las semillas de sus prompts.
- **`M_eval`** — reservado; sobre él se calcula la puntuación reportada de las
  tres condiciones, y ninguna lo observa durante su bucle.

<p align="center">
  <img src="fig/Figura_2.png" alt="Partición del conjunto de mutantes" width="660">
</p>

<p align="center">
  <em>Figura 2. Partición del conjunto de mutantes en señal y evaluación.</em>
</p>

B sigue midiendo sobre `M_señal` dentro de su bucle —lo necesita para elegir la
siguiente semilla—, pero esa medición interna nunca produce el número reportado.

---

## Resultados

<p align="center">
  <img src="fig/Figura_3.png" alt="Puntuación de mutación media por condición" width="720">
</p>

<p align="center">
  <em>Figura 3. Puntuación de mutación media por condición sobre la mitad reservada.</em>
</p>

Sobre los doce sujetos medibles, ambas condiciones con refinamiento superan a la
generación sin refinamiento de forma significativa y **sin un solo sujeto en
dirección contraria** (Wilcoxon = 0 en ambos contrastes; B frente a A, p = 0,012;
C frente a A, p = 0,008). Entre las dos señales, en cambio, **no se detecta
diferencia** en capacidad de detección: diferencia media de 0,095 a favor de la
señal de mutantes, p = 0,297, con intervalo de confianza al 95 % de −0,020 a
0,235, que incluye el cero.

El perfil de costo sí difiere de forma marcada, y en sentido opuesto: la señal de
mutantes requiere **3,9 veces más** invocaciones a la herramienta de construcción
que la semántica (133,4 frente a 33,9 por celda) y duplica el tiempo de pared,
mientras que la semántica resulta alrededor de una vez y media más costosa en
tiempo de modelo. No es una ventaja unilateral, sino un desplazamiento del costo
desde la infraestructura de ejecución hacia la inferencia.

### Tabla 7 — Sujetos experimentales

Los quince sujetos, congelados antes de la primera ejecución definitiva e
identificados por proyecto, clase, método y sentencia —nunca por índice
posicional—. *Mutantes generados* es la salida bruta del mutador; *mutantes tras
deduplicación y filtrado* es el conjunto congelado sobre el que se puntúa.

| Proyecto | Clase | Método | Mutantes generados | Mutantes tras deduplicación y filtrado | Medible |
|---|---|---|---:|---:|:---:|
| commons-lang 3.8.1 | LocaleUtils | toLocale | 38 | 34 | Sí |
| commons-lang 3.8.1 | ArrayUtils | insert | 37 | 29 | Sí |
| commons-lang 3.8.1 | Fraction | getReducedFraction | 37 | 37 | Sí |
| commons-lang 3.8.1 | StringUtils | stripStart | 35 | 26 | Sí |
| commons-lang 3.8.1 | CharSetUtils | squeeze | 34 | 26 | Sí |
| commons-codec 1.11 | QuotedPrintableCodec | decodeQuotedPrintable | 34 | 30 | No |
| commons-cli 1.4 | PatternOptionBuilder | parsePattern | 32 | 24 | Sí |
| commons-lang 3.8.1 | DurationFormatUtils | formatDurationWords | 31 | 31 | Sí |
| commons-lang 3.8.1 | Conversion | intArrayToLong | 28 | 28 | Sí |
| commons-codec 1.11 | BinaryCodec | fromAscii | 28 | 24 | No |
| commons-codec 1.11 | Base64 | isBase64 | 23 | 23 | Sí |
| commons-codec 1.11 | URLCodec | decodeUrl | 23 | 19 | No |
| commons-lang 3.8.1 | ExceptionUtils | removeCommonFrames | 22 | 14 | Sí |
| commons-lang 3.8.1 | ClassUtils | toClass | 21 | 13 | Sí |
| commons-lang 3.8.1 | InheritanceUtils | distance | 21 | 13 | Sí |
| **Total** | | | **444** | **371** | **12/15** |

*Fuente: elaboración propia.*

Los tres sujetos no medibles son los métodos de `commons-codec` con retorno de
arreglo: sus aserciones comparan contra valores esperados que no son literales
escalares, la reescritura del anclaje no puede reconstruirlos y la ronda inicial
los descarta en su totalidad. Es una frontera declarada del instrumento, que se
mantuvo sin extender durante todo el experimento para no modificar un componente
compartido a mitad de la ejecución.

### Tabla 5 — Composición de los conjuntos de mutantes detectados

Señal de mutantes (B) frente a señal semántica (C): cuántos mutantes detecta cada
condición que la otra no, sobre la mitad reservada.

| Sujeto | Relación | Solo B | Solo C | Ambos |
|---|---|---:|---:|---:|
| ArrayUtils.insert | cruzado | 1 | 4 | 7 |
| Fraction.getReducedFraction | B ⊃ C | 10 | 0 | 8 |
| CharSetUtils.squeeze | B ⊃ C | 7 | 0 | 3 |
| Conversion.intArrayToLong | B ⊃ C | 4 | 0 | 8 |
| LocaleUtils.toLocale | B ⊃ C | 1 | 0 | 0 |
| ClassUtils.toClass | C ⊃ B | 0 | 1 | 1 |
| InheritanceUtils.distance | C ⊃ B | 0 | 1 | 4 |
| StringUtils.stripStart | idénticos | 0 | 0 | 7 |
| PatternOptionBuilder.parsePattern | idénticos | 0 | 0 | 5 |
| DurationFormatUtils.formatDurationWords | idénticos | 0 | 0 | 15 |
| Base64.isBase64 | idénticos | 0 | 0 | 9 |
| ExceptionUtils.removeCommonFrames | idénticos | 0 | 0 | 3 |
| **Total** | | **23** | **6** | **70** |

*Fuente: elaboración propia.*

La relación predominante es de **inclusión o identidad**: la señal de mutantes
cubre estrictamente a la semántica en cuatro sujetos, la semántica a la de
mutantes en dos, y ambas coinciden en cinco. El patrón cruzado aparece en un solo
sujeto.

**El criterio de agregación no es indiferente.** Cada celda corresponde a la
última repetición con datos. Tomando la unión de las tres repeticiones el patrón
cruzado aparece igualmente en 1 de 12 sujetos; exigiendo la **intersección**
desaparece por completo (0 de 12), porque los mutantes que solo la señal
semántica detecta lo fueron en dos de las tres repeticiones y no en la primera.
La causa está identificada: la salida estructurada del agente semántico no es
reproducible entre cargas del modelo, mientras que la generación en texto plano
sí lo es.

---

## Requisitos

- Linux, Docker y Docker Compose
- [Ollama](https://ollama.com) nativo, con el modelo descargado
  (`qwen2.5-coder:14b` para los resultados reportados)
- ~10 GB de disco para la imagen, la caché de Maven y los artefactos de corrida

## Puesta en marcha

Los árboles de terceros **no** se redistribuyen aquí; se reconstruyen desde
[THIRD_PARTY.md](THIRD_PARTY.md) antes de construir la imagen.

```bash
cp docker/.env.example docker/.env          # elegir LLM_MODEL / LLM_BASE_URL
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml run --rm runner bootstrap
```

## Reproducción

Cada fase del desarrollo dejó una **compuerta ejecutable** que corre contra Maven
real. Conviene ejecutarlas antes de gastar cómputo: si pasan, el arnés se comporta
como cuando se produjeron los resultados reportados.

```bash
R="docker compose -f docker/docker-compose.yml run --rm runner"

$R unit                # lógica pura, sin Maven ni red
$R gate-f1             # inyectar → compilar → ejecutar → clasificar   (10/10)
$R gate-f2             # generación de mutantes + puntuación            (8/8)
$R gate-f3             # anclaje al comportamiento observado           (10/10)
$R gate-f4             # bucle de aumentación, modelo guionizado       (10/10)
$R gate-f6-critic      # condición C + filtro de invariante de A       (24/24)
$R gate-f7-partition   # partición disjunta señal/evaluación           (13/13)
```

Una corrida individual de una condición sobre un sujeto:

```bash
docker compose -f docker/docker-compose.yml run --rm \
  -e LLM_PROVIDER=local -e LLM_MODEL=qwen2.5-coder:14b \
  -e MUTAP_SUBJECT=Zappos_zappos-json -e MUTAP_CLASS=Strings -e MUTAP_METHOD=isNumber \
  -e MUTAP_PARTITION_SEED=20260728 \
  runner run-f4-real       # run-a-real → A,  run-c-real → C
```

La rejilla completa (15 sujetos × 3 condiciones × 3 repeticiones = 135 celdas) es
reanudable y consume unas 15 horas de cómputo desatendido:

```bash
# provisión de los sujetos, DESDE EL ANFITRIÓN (ver la guía de replicación)
MUTAP_D4J_REPOS="$D4J_HOME/project_repos" MUTAP_D4J_DEST="$PWD/out/d4j_subjects" \
  python3 -m mutap_java.d4j_provision

docker compose -f docker/docker-compose.yml run -d --name f7-grid \
  -e LLM_MODEL=qwen2.5-coder:14b -e MUTAP_PARTITION_SEED=20260728 runner f7-grid

./progreso.sh                                             # progreso, solo lectura
docker compose -f docker/docker-compose.yml run --rm runner f7-analyze
```

---

## Documentación

| Documento | Contenido |
|---|---|
| [docs/INFORME_ARQUITECTURA_REPLICACION.md](docs/INFORME_ARQUITECTURA_REPLICACION.md) | **Empezar aquí para ejecutar o extender el sistema.** Arquitectura, flujo de datos, entradas y salidas, componentes, patrones y las trampas de replicación |
| [docs/DIAGRAMAS_ARQUITECTURA.md](docs/DIAGRAMAS_ARQUITECTURA.md) | Figuras del pipeline en Mermaid, con la correspondencia etapa por etapa frente a la figura de MuTAP |
| [docs/INFORME_ESCALA_F7.md](docs/INFORME_ESCALA_F7.md) | Estudio a escala sobre 15 sujetos con la partición activa, y el brazo de generalización con un segundo modelo |
| [docs/INFORME_ABLACION_ABC.md](docs/INFORME_ABLACION_ABC.md) | La ablación A/B/C: qué aporta cada capa de refinamiento |
| [docs/INFORME_EVIDENCIA.md](docs/INFORME_EVIDENCIA.md) | Evidencia cualitativa de que el mecanismo reimplementado reproduce el patrón algorítmico de las fuentes |
| [docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md) | Registro de decisión sobre la elección del modelo |
| [THIRD_PARTY.md](THIRD_PARTY.md) · [NOTICE](NOTICE) | Procedencia y atribución de todo el trabajo de terceros referenciado |

---

## Política del repositorio

Aquí solo se versiona código y documentos propios. MuTAP, ChatTester, los
proyectos sujeto y los artículos **no** se redistribuyen: se referencian y se
reconstruyen desde [THIRD_PARTY.md](THIRD_PARTY.md). Los artefactos de corrida
bajo `out/` son regenerables y tampoco se versionan; el diseño experimental
congelado que produjo las cifras reportadas —`mutap_java/subjects_f7.json`,
incluido el commit fijado de cada proyecto sujeto— **sí** está versionado, de modo
que cualquier número reportado puede rastrearse hasta sus entradas exactas.

## Licencia

[MIT](LICENSE) para el contenido de este repositorio. Los trabajos de terceros
conservan sus propias licencias; véase [NOTICE](NOTICE).

## Cita

```bibtex
@inproceedings{alape2026refinement,
  author    = {Alape Ávila, Cristian Leonardo},
  title     = {Efecto de la señal de refinamiento en la calidad de oráculos de
               prueba generados por modelos de lenguaje de código abierto},
  booktitle = {XVI Congreso Internacional de Computación (CICOM)},
  year      = {2026},
  url       = {https://github.com/criss201x/mutap-java}
}
```

El estudio se apoya en dos trabajos previos, ninguno de los cuales se redistribuye aquí:

- A. M. Dakhel *et al.*, «Effective test generation using pre-trained Large
  Language Models and mutation testing», *Information and Software Technology*,
  vol. 171, art. 107468, 2024.
- Z. Yuan *et al.*, «Evaluating and Improving ChatGPT for Unit Test Generation»,
  *Proceedings of the ACM on Software Engineering*, vol. 1, n.º FSE, art. 76, 2024.
