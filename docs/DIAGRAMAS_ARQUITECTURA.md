# Diagramas de arquitectura — figuras del pipeline

Figuras al estilo de las de MuTAP y ChatTester: el pipeline completo de un vistazo. Complementan los diagramas ASCII de [INFORME_ARQUITECTURA_REPLICACION.md](INFORME_ARQUITECTURA_REPLICACION.md), que muestran *topología de despliegue* y *capas de software*; estas muestran **flujo de proceso**.

> **Correspondencia con la numeración del artículo.** Este documento numera sus
> figuras de forma independiente. La Figura 1 del artículo (diseño de ablación)
> es la **Figura 2** de aquí; la Figura 2 del artículo (partición señal/evaluación)
> es la **Figura 3**. Las versiones publicadas en el artículo están renderizadas
> en `fig/` en la raíz del repositorio.

Escritas en **Mermaid**: GitHub las renderiza en línea, y [mermaid.live](https://mermaid.live) las exporta a SVG/PNG para el artículo. El texto de este archivo es la fuente editable.

---

## Figura 1 — Pipeline de la condición B (el bucle migrado de MuTAP)

La figura equivalente a la del artículo de MuTAP. Es el bucle de aumentación completo: generar, refinar, medir, y si queda un mutante vivo, volver a preguntar mostrándoselo al modelo.

```mermaid
flowchart LR
    PUT[("Método focal<br/>del sujeto")] --> IP["Prompt inicial<br/>zero-shot"]
    IP --> LLM(("LLM"))

    subgraph REF["Refinamiento — tronco compartido"]
        CR["Reparación de compilación<br/>mvn test-compile"]
        BR["Reparación de comportamiento<br/>sondas vs PUT prístino"]
        CR -->|compila| BR
    end

    LLM --> CR
    BR --> SUITE["Suite acumulada<br/>append-only"]
    SUITE --> MT["Prueba de mutación<br/>sobre M_signal"]
    MT --> Q{"¿queda un superviviente<br/>NO usado aún?"}
    Q -->|no| SCORE["Puntuación sobre M_eval<br/>mitad reservada"]
    SCORE --> MS(["MS reportado"])
    Q -->|sí| AUG["Prompt aumentado<br/>+ mutante verbatim"]
    AUG --> LLM
    CR -.->|"no compila:<br/>re-prompt con el error"| LLM
    MUT["FocalMethodMutator<br/>ROR · LCR · COD · INC"] --> FZ[("conjunto-señal<br/>CONGELADO")]
    FZ --> MT

    style FZ fill:#e8e8e8,stroke:#555
    style MS fill:#d4edda,stroke:#28a745
    style Q fill:#fff3cd,stroke:#e0a800
```

**Las tres diferencias respecto de la figura de MuTAP que la migración obligó a introducir** —y que conviene señalar al comparar ambas figuras—: el conjunto-señal se **congela** antes de la ronda 0 y nunca se regenera; el rombo de decisión no pregunta *"¿hay supervivientes?"* sino *"¿hay un superviviente **no usado**?"* (regla de no-reutilización, un mutante siembra como máximo una ronda); y el puntaje reportado no sale del conjunto que alimentó el bucle, sino de una **mitad reservada** que ninguna condición vio.

### Correspondencia con la figura de MuTAP

| Etapa en la figura de MuTAP | En este proyecto | Nota |
|---|---|---|
| `PUTs` | Método focal de un sujeto Java | ChatTester (F0–F6) o Defects4J (F7) |
| `Initial Prompt` | `prompts.initial_prompt` | — |
| `Zero-shot` / `Few-shot Learning` | **solo zero-shot** | Few-shot descartado (D6.1): muleta de una generación de modelos ya superada |
| `LLMC` | `llm.py` → `OllamaLLM` | `qwen2.5-coder:14b`, `temperature=0` |
| `Test Cases` | Suite candidata | — |
| `Syntax Fixer` | `orchestrator.compile_repair` | Maven real + re-prompt con el error del compilador |
| `Intended Behavior Repair` | `behavior_repair.py` | Sobre el **AST**, no `split('==')` como el original |
| `Mutation Testing` ← `MutPy` | `mutation_score.py` ← `FocalMethodMutator` | Mutador **propio** (JavaParser): MutPy no aplica a Java, y se necesita el fuente mutado para el prompt |
| `Surviving Mutants` | `LoopState.survived` | — |
| `Is there any surviving mutants?` | `should_stop()` | Cuatro razones de parada explícitas, no una |
| `Prompt Augmentation` | `prompts.augmented_prompt` | Conserva la estructura del Alg. 5 |
| `Oracle Minimization` | **no implementado** | Alg. 6, planificado como opcional para F6 y nunca hecho: no hace falta para los tres patrones de verificación |
| `Final Test Cases` | `final_suite.java` + puntuación sobre `M_eval` | La mitad reservada es un añadido de F7, sin equivalente en el original |

---

## Figura 2 — La ablación A/B/C: mismo tronco, una sola variable

Esta figura no tiene equivalente en los artículos fuente: es el diseño experimental propio. Lo que debe leerse de ella es que **todo lo que no es la señal de fortalecimiento es literalmente el mismo código** en las tres condiciones.

```mermaid
flowchart TB
    START["Método focal + prompt inicial zero-shot<br/>(respuesta byte-idéntica en las tres condiciones)"]
    LLM(("LLM"))
    CR["Reparación de compilación<br/>SINTÁCTICA — constante en A, B y C"]

    START --> LLM --> CR

    CR --> AEND["<b>CONDICIÓN A</b><br/>sin anclaje · sin iteración<br/>una sola pasada"]
    CR --> BR["Reparación de comportamiento<br/>SEMÁNTICA — frontera A vs B y C"]

    BR --> BLOOP["<b>CONDICIÓN B</b><br/>señal: mutante superviviente"]
    BR --> CLOOP["<b>CONDICIÓN C</b><br/>señal: crítico semántico"]

    CRITIC["critic_agent.py<br/>ve SOLO: código focal +<br/>texto de las aserciones actuales"]
    CLOOP <--> CRITIC

    BLOOP -.->|"re-prompt con el mutante"| LLM
    CLOOP -.->|"re-prompt con la aserción propuesta"| LLM

    FILT["filtro de oráculo de regresión<br/>(D6.3 — solo A lo necesita)"]
    AEND --> FILT --> SCORE
    BLOOP --> SCORE
    CLOOP --> SCORE

    SCORE["Medición post-hoc sobre M_eval<br/>el MISMO instrumento para las tres"]
    SCORE --> MS(["MS comparable"])

    style CRITIC fill:#f8d7da,stroke:#c82333,stroke-dasharray: 5 5
    style AEND fill:#e2e3e5,stroke:#555
    style BLOOP fill:#cce5ff,stroke:#004085
    style CLOOP fill:#d4edda,stroke:#155724
    style MS fill:#d4edda,stroke:#28a745
```

**La caja roja punteada es la afirmación central de la condición C**, y es arquitectónica, no una promesa de redacción del prompt: `critic_agent.py` no importa `mutation`, `mutation_score`, `surefire`, `maven`, `sandbox` ni `behavior_repair`, y un test inspecciona esa lista de imports **sobre el AST**. Cruzar la barrera es un test en rojo.

**Por qué A lleva un filtro extra:** sin reparación de comportamiento, A puede producir una suite fácticamente incorrecta; como cualquier fallo de aserción cuenta como muerte de mutante, esa suite reportaría un MS inflado. El filtro la corre primero contra el PUT prístino y descarta los métodos que fallan ahí. El puntaje sin filtrar se conserva como `ms_unfiltered` para que la inflación sea auditable.

---

## Figura 3 — La partición señal/evaluación (F7)

El núcleo metodológico de la fase 7. Corrige un sesgo estructural: hasta F6, B se puntuaba sobre los mismos mutantes que se le habían mostrado.

La condición B sigue midiendo sobre el conjunto-señal **dentro de su propio bucle**, porque necesita saber qué mutantes continúan vivos para elegir la semilla de la siguiente ronda; esa medición interna, sin embargo, nunca produce el número reportado. La figura ilustra el flujo completo: el ciclo recuadrado en ámbar es exactamente esa relación causal —medir → saber quién sigue vivo → elegir semilla → generar → volver a medir—, y la puntuación que de verdad se reporta (recuadro verde, al cierre del flujo) sale única y exclusivamente de `M_eval`, un conjunto que ese ciclo jamás toca.

```mermaid
flowchart TB
    GEN["Generación + deduplicación<br/>+ filtro de nonatos"] --> FROZEN[("signal_set.json<br/>CONGELADO — N mutantes")]
    FROZEN --> PART{{"partición sembrada<br/>estrato = operador, línea"}}

    PART --> SIG[("M_signal ≈ N/2")]
    PART --> EVAL[("M_eval ≈ N/2")]

    subgraph LOOP["Bucle interno de B — se repite por ronda"]
        direction LR
        MEAS["mide sobre<br/>M_signal"] --> KNOW["sabe qué mutantes<br/>siguen vivos"]
        KNOW --> PICK["elige la próxima<br/>semilla no usada"]
        PICK --> AUG["prompt aumentado<br/>→ LLM → nueva AUT"]
        AUG --> MEAS
    end

    SIG --> LOOP
    NOTE1["loop_ms<br/>nunca se reporta"]
    LOOP -.- NOTE1

    BSUITE["suite final de B"]
    LOOP -->|"al agotar<br/>los supervivientes"| BSUITE

    SCORE["Puntuación final<br/>A, B y C — sobre M_eval"]
    BSUITE --> SCORE
    EVAL --> SCORE

    NOTE2["A y C construyen su suite<br/>sin tocar M_signal en ningún momento"]
    NOTE2 -.- SCORE

    SCORE --> MS(["MS reportado"])

    style FROZEN fill:#cfd8dc,stroke:#37474f,stroke-width:1.5px
    style PART   fill:#eceff1,stroke:#37474f,stroke-width:1px
    style SIG    fill:#a9cce3,stroke:#1b4f72,stroke-width:1.5px
    style EVAL   fill:#a9dfbf,stroke:#1e7145,stroke-width:1.5px
    style LOOP   fill:#f9e79f,stroke:#9a7d0a,stroke-width:1.5px,stroke-dasharray:5 3
    style NOTE1  fill:#fdfaf0,stroke:#9a7d0a,stroke-width:1px,stroke-dasharray:2 2
    style NOTE2  fill:#f5f5f5,stroke:#616161,stroke-width:1px,stroke-dasharray:2 2
    style MS     fill:#a9dfbf,stroke:#1e7145,stroke-width:2px
```

La estratificación no es cosmética: asignar al azar podría dejar toda una rama del método focal de un solo lado, y las dos mitades dejarían de medir cosas comparables. `partition.select()` **lanza excepción** si el conjunto no fue particionado, en vez de caer en silencio al conjunto completo — que es exactamente el sesgo que el módulo existe para eliminar.

**Verificado contra el código, no solo redactado:** el orden causal del ciclo ámbar reproduce exactamente `orchestrator.run_loop` — cada ronda mide (`measure`), funde el resultado en el estado (`_merge_partition`), y solo entonces `next_survivor()` elige la semilla de la ronda siguiente a partir de ese estado actualizado. La caja gris punteada existe porque, sin ella, la figura sugeriría que solo B llega a la puntuación final; A y C construyen su propia suite sin haber tocado `M_signal` en ningún momento, y las tres se puntúan con el mismo instrumento (`M_eval`) para ser comparables.

---

## Figura 4 — Reparación de comportamiento, en detalle

Expande la caja `Intended Behavior Repair` de la figura de MuTAP. Es lo que convierte una suite generada en un **oráculo de regresión**: toda aserción que sobrevive pasa contra el método focal sin mutar.

```mermaid
flowchart LR
    M["Un método @Test<br/>con N aserciones"]
    SPLIT["AssertionSplitter<br/>(JavaParser)"]
    P["N sondas<br/>prefijo compartido + 1 aserción"]
    RUN["mvn test — UNA sola pasada<br/>contra el PUT PRÍSTINO"]
    V{"veredicto de<br/>la sonda i"}

    M --> SPLIT --> P --> RUN --> V

    V -->|PASS| KEEP["KEEP<br/>ya coincide con el PUT"]
    V -->|"ASSERT_FAIL<br/>assertTrue / assertFalse"| FLIP["FLIP<br/>invierte la llamada"]
    V -->|"ASSERT_FAIL<br/>assertEquals con literal"| RW["REWRITE<br/>con el valor real observado"]
    V -->|"ASSERT_FAIL<br/>esperado NO literal"| D1["DISCARD"]
    V -->|"RUNTIME_ERROR<br/>SKIPPED"| D2["DISCARD"]

    PLAN["Plan de reparación<br/>(índice → acción)"]
    KEEP --> PLAN
    FLIP --> PLAN
    RW --> PLAN
    D1 --> PLAN
    D2 --> PLAN

    PLAN --> REP["AssertionRepairer"]
    REP --> OUT(["Método reconstruido<br/>= oráculo de regresión"])
    REP -.->|"si TODAS se descartaron"| REGEN["regenerate<br/>(degradación visible)"]

    style OUT fill:#d4edda,stroke:#28a745
    style D1 fill:#f8d7da,stroke:#c82333
    style D2 fill:#f8d7da,stroke:#c82333
    style REGEN fill:#fff3cd,stroke:#e0a800
```

**Dos decisiones de diseño visibles en esta figura:**

*Las N sondas se ejecutan en **una sola** pasada de Surefire*, no en N subprocesos como el original. El divisor empaqueta cada aserción como su propio `@Test` dentro de una clase desechable, así que un solo `mvn test` produce los N veredictos.

*`REWRITE` solo reconstruye literales escalares* (booleano, entero, char, String). Un `assertEquals` cuyo valor esperado sea una variable local, una expresión o un arreglo se clasifica `EQUALS_NONLITERAL` y cae en `DISCARD`. Es una frontera conocida de la v1 y explica por qué ciertos métodos (`byte[] → byte[]`, aritmética de bits) no resultan medibles — ver [INFORME_ESCALA_F7.md §4](INFORME_ESCALA_F7.md).

---

## Figura 5 — Ejecución a escala (rejilla F7)

Cómo una celda individual se convierte en 135, y cómo el lote sobrevive a interrupciones.

```mermaid
flowchart LR
    SUBJ[("subjects_f7.json<br/>15 sujetos CONGELADOS")] --> GRID["run_grid.py"]
    GRID --> PRE{"¿responde<br/>el LLM?"}
    PRE -->|no| ABORT(["rc=3 — no arranca:<br/>un servidor caído no es<br/>un resultado experimental"])
    PRE -->|sí| LOOP["siguiente celda<br/>sujeto × condición × repetición"]
    LOOP --> SKIP{"¿ya está<br/>en el ledger?"}
    SKIP -->|"sí — resumible"| MORE
    SKIP -->|no| RUN["subprocess<br/>run_a · run_experiment · run_c"]
    RUN --> LED[("ledger<br/>escritura atómica<br/>temp + rename")]
    LED --> MORE{"¿quedan<br/>celdas?"}
    MORE -->|sí| LOOP
    MORE -->|no| ANA["analyze_grid.py"]
    ANA --> TABLES(["tablas del informe<br/>MS por condición · complementariedad B↔C"])

    style SUBJ fill:#e8e8e8,stroke:#555
    style LED fill:#cce5ff,stroke:#004085
    style ABORT fill:#f8d7da,stroke:#c82333
    style TABLES fill:#d4edda,stroke:#28a745
```

El ledger es lo que hace el lote **reanudable**: una rejilla de ~15 h debe sobrevivir a una hibernación de la máquina, y de hecho lo hizo. El chequeo previo del LLM existe porque, sin él, un Ollama caído convierte cada celda en un fallo registrado que después hay que distinguir a mano de un fallo experimental real — pasó, y costó 12 celdas.

---

## Notas de uso

- **Exportar para el artículo:** pegar el bloque en [mermaid.live](https://mermaid.live) → *Actions* → *SVG/PNG*. El SVG es vectorial y escala sin pérdida para impresión. Desde línea de comandos, sin abrir el navegador:
  ```bash
  npx @mermaid-js/mermaid-cli -i figura.mmd -o figura.svg
  ```
- **Colores y escala de grises:** los rellenos pastel de Mermaid, por sí solos, **no** garantizan legibilidad en blanco y negro — se verificó calculando la luminancia perceptual de cada color (fórmula ITU-R BT.709) y el relleno de cinco nodos semánticamente distintos puede caer en un rango de menos de 10 puntos porcentuales, indistinguible a simple vista. La Figura 3 (revisada 2026-08-03) corrige esto codificando cada categoría por **tres canales redundantes**, no solo color: forma del nodo (cilindro = dato congelado, hexágono = decisión/transformación, óvalo = salida final), estilo de borde (punteado = proceso iterativo o anotación, sólido = el resto) y luminancia del **borde**, no del relleno (los bordes sí quedan separados por ≥20 puntos). Si la revista exige escala de grises, basta con borrar las líneas `style`: la forma y el patrón de línea siguen distinguiendo las categorías.
- **Si se editan:** el trazado automático de Mermaid (dagre) degrada rápido cuando se añaden aristas que cruzan la espina del flujo. La primera versión de la Figura 1 incluía dos aristas extra —del método focal al mutador, y del conjunto congelado a la puntuación— y el resultado fue ilegible: las etapas quedaron dispersas en lugar de en línea. **Conviene volver a renderizar tras cada edición** y preferir una nota al pie sobre una arista más.
- **Negritas en las etiquetas:** las Figuras 2 y 3 usan `<b>…</b>`, que funciona en `mermaid-cli` y en GitHub. Si un renderizador las muestra como texto literal, sustituir por mayúsculas.

---

*Diagramas escritos el 2026-07-31 contra el código en su estado final (F0–F7 cerradas). Cada etapa dibujada corresponde a una función existente; las etapas de las figuras originales que este proyecto no implementa —`Few-shot Learning`, `Oracle Minimization`— se marcan como tales en la tabla de correspondencia en vez de omitirse en silencio. Las cinco figuras se verificaron renderizándolas con `mermaid-cli` y revisando el resultado, no solo comprobando que la sintaxis compilara.*
