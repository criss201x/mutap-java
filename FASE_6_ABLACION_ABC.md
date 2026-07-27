# Fase 6 — Ablación A/B/C: el agente crítico como señal semántica de fortalecimiento

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md), continuación de [FASE_5_VERIFICACION.md](FASE_5_VERIFICACION.md) y de [docs/INFORME_EVIDENCIA.md](docs/INFORME_EVIDENCIA.md) (cerrado, no se reabre — F6 produce un informe hermano). Este documento **planifica** F6; nada de lo descrito está implementado aún.

**Compuerta de salida de F6:** (1) `GATE-F6-CRITIC PASS` con crítico guionizado (mecánica del bucle C verificada sin modelo real y sin mutantes en el bucle); (2) corridas reales de A y C sobre el sujeto piloto (`Strings.isNumber`), ≥3 repeticiones cada una; (3) protocolo de inspección manual de validez de constructo **ejecutado y documentado** (no solo definido); (4) informe comparativo A/B/C con la matriz por-mutante pre-registrada en §5.4.

> **F6 COMPLETADA (2026-07-27).** Las cuatro compuertas se cumplieron: `GATE-F6-CRITIC PASS (24/24)`; 3 repeticiones de A y de C sobre ambos sujetos; inspección manual de las 39 intervenciones del crítico (39/39 semánticas); y el informe comparativo en **[docs/INFORME_ABLACION_ABC.md](docs/INFORME_ABLACION_ABC.md)**. Resultado principal: **patrón cruzado** — C mata `m014` (que B nunca mató, ni mostrándoselo) y falla en `m025` (que B mata siempre), lo que respalda **combinar** ambas señales, no sustituir una por otra. Detalle de lo hallado durante la ejecución en §10.

---

## 1. Objetivo y pregunta empírica

**Qué es F6:** una ablación de **una sola variable** — la *señal de fortalecimiento* de la suite — con el tronco (generador inicial + compile-repair + behavior repair) constante entre condiciones:

- **A** — línea base sin refinamiento: el LLM genera el test en una sola pasada. Sin ejecución correctiva de aserciones, sin iteración. Mide cuánto aporta *cualquier* refinamiento sobre la generación cruda.
- **B** — la condición ya implementada y medida (F0–F5): behavior repair ancla las aserciones a la salida real del PUT, y el bucle inyecta mutantes supervivientes del conjunto-señal en el prompt, hasta agotar supervivientes o `r_max`.
- **C** — la propuesta: mismo tronco que B, pero la señal de fortalecimiento es un **agente crítico** que razona sobre la especificación implícita del método (postcondiciones, casos límite, fuerza discriminativa), **sin ver mutantes ni el conjunto-señal**.

**Los dos planos, y por qué la barrera se aplica donde se aplica:** el behavior repair opera en el plano de *corrección* (¿la aserción afirma lo que el PUT realmente hace?); la señal de fortalecimiento opera en el plano de *suficiencia* (¿la suite discrimina lo bastante?). B y C comparten el primer plano por completo — incluida la ejecución real contra el PUT. La barrera de aislamiento aplica **solo al segundo plano, y solo en C**: el crítico no puede recibir nada derivado de ejecución o mutación, porque si lo recibiera, C dejaría de ser una señal semántica y colapsaría a una variante de B.

**Pregunta empírica pre-registrada** (anclada a §5.2/§5.2.1 del informe de evidencia): en B, `m014` y `m027` sobrevivieron aun mostrados explícitamente; el diagnóstico con pista genérica mató `m027` pero no `m014`. ¿El razonamiento semántico explícito de C cierra esa brecha donde la señal de mutantes no lo logró? Las lecturas posibles quedan fijadas **antes** de correr en §5.4.

**Estado de partida:**

| Condición | Estado | Detalle |
|---|---|---|
| A | **Parcial** | La generación inicial existe *dentro* de B (round 0 de `run_loop`), pero no como condición aislada y medible: en B siempre pasa por behavior repair. Falta el punto de entrada propio y la política de medición (§2.3) |
| B | **Completa** | 3 repeticiones × 2 sujetos, deterministas, con datos crudos persistidos en `out/f4-real/`. **No se re-corre**: sus corridas existentes son los datos de B |
| C | **No existe** | Todo §3 es nuevo |

---

## 2. Definición operativa de las tres condiciones

| Componente | A | B | C |
|---|---|---|---|
| Prompt inicial + `SYSTEM_WRITE` | ✔ idéntico | ✔ idéntico | ✔ idéntico |
| Extracción de la respuesta inicial (regex de bloque ```` ``` ````) | ✔ idéntica | ✔ idéntica | ✔ idéntica |
| Compile-repair (presupuesto 2, `SYSTEM_REPAIR`) | ✔ idéntico | ✔ idéntico | ✔ idéntico |
| Behavior repair contra el PUT prístino | ✘ | ✔ | ✔ idéntico |
| Señal de fortalecimiento | — (ninguna) | mutante superviviente en el prompt | crítico semántico (§3) |
| Salida de las rondas de fortalecimiento | — | regex de bloque ``` ``` | JSON estructurado (§3.3) |
| Parada | tras la generación | `MS_100` / `NO_UNUSED_SURVIVORS` / `ROUND_BUDGET` | `CRITIC_NO_PROPOSALS` / `CRITIC_FIXPOINT` / `ROUND_BUDGET` / `CRITIC_PARSE_ERROR` (§3.4) |
| `r_max` | n/a | 10 | 10 (idéntico) |
| Medición | post-hoc sobre el conjunto-señal congelado (§4) | inline (es su señal) + re-medición final | post-hoc sobre el conjunto-señal congelado (§4) |

### 2.1 D6.1 — El generador de A es zero-shot (el del tronco), no few-shot ✔ *validada*

La descripción inicial de A decía "a partir de ejemplos few-shot". El prompt inicial **implementado** (`prompts.py`, traducción fiel de MuTAP a chat+Java) es zero-shot: contexto de clase + método focal + instrucción, sin ejemplos. Se decide zero-shot, y **no como concesión a los datos ya recolectados sino como la opción metodológicamente más defendible**, por tres razones independientes que convergen:

1. **El few-shot de las fuentes era una necesidad técnica de su generación de modelos, no un principio de diseño.** GPT-3.5 y Codex no estaban afinados con instrucción como lo están los modelos actuales; los ejemplos compensaban esa carencia mostrando formato y estilo esperados. `qwen2.5-coder` es instruction-tuned de forma extensiva y específica para código: su comportamiento zero-shot ya *es* lo que el few-shot intentaba inducir artificialmente en 2023-2024. Trasplantarlo sería redundante en el mejor caso.
2. **En el peor caso, sería una fuente de contaminación nueva.** Los ejemplos sesgarían el estilo de las aserciones generadas (qué casos ilustran, qué estructura sintáctica usan) — y como el generador es **parte del tronco común**, ese sesgo contaminaría por igual el punto de partida de A, B y C, justo la pieza que la ablación necesita constante y neutra.
3. **Coherencia interna con un precedente ya sentado y documentado.** Es exactamente el mismo tipo de decisión que la eliminación del truco de completado de Codex ([FASE_4_BUCLE.md](FASE_4_BUCLE.md) §4): una adaptación deliberada y razonada frente a un artefacto de 2023-2024 que ya no aplica a modelos de 2026, no una desviación silenciosa. Que se documente en el mismo registro que aquella es parte del argumento.

La evidencia ya recolectada lo respalda indirectamente: el generador zero-shot implementado produjo, sobre ambos sujetos, tests compilables y con aserciones razonables sin ningún ejemplo.

Consecuencia verificable: con `temperature=0` y prompt idéntico, la generación de A será **byte-idéntica** al `round_0/response.java` ya persistido en las corridas de B (determinismo verificado 3/3). Esto se convierte en un chequeo de integridad, no en una debilidad: si difieren, algo cambió que no debía.

### 2.2 D6.2 — Tres capas, no dos: compile-repair es infraestructura constante; behavior repair es la frontera A↔(B,C)

El protocolo agrupaba implícitamente "sin anclaje ni refinamiento" como un solo bloque. Son **tres capas lógicamente distintas**, y nombrarlas por separado es lo que hace interpretable a A:

| Capa | Naturaleza | Qué determina | Estatus en el experimento |
|---|---|---|---|
| **Compile-repair** | Corrección **sintáctica** (imports, tipos, símbolos) | Si el código *corre* | **Constante en A, B y C** — infraestructura, no variable |
| **Behavior repair** | Corrección **semántica de valores** (ejecuta el PUT real, ancla la aserción a la salida verdadera: FLIP / REWRITE / DISCARD) | Si la aserción es *correcta* | **Frontera A ↔ (B, C)** |
| **Señal de fortalecimiento** | Suficiencia: qué falta por cubrir | Si la suite *discrimina* | **Única variable B ↔ C** |

Sin compile-repair, una suite que no compila tiene MS trivialmente nulo — y esa nulidad no dice nada sobre la calidad de las aserciones del generador, solo que hubo un error de sintaxis. El dato de ChatTester citado en el informe de evidencia (un LLM general produce ~24.8 % de tests ejecutables) da la magnitud: sin compile-repair, la mayoría de las mediciones de A serían **no-mediciones**, y el contraste A-vs-(B,C) degeneraría en "compiló o no compiló" en vez de un contraste sobre calidad de oráculos. Se mantiene con el mismo presupuesto (2) y el mismo `SYSTEM_REPAIR` del tronco.

**Nota de validez (registrada una vez, para prevenir la objeción):** el compile-repair no cruza hacia el territorio del behavior repair ni filtra señal semántica encubierta. Lo que se le reinyecta al modelo es el mensaje del compilador, que es estrictamente sintáctico —tipos, símbolos no encontrados, imports faltantes—: `javac` no ejecuta el método focal y no tiene forma de saber cuál sería el valor correcto de una aserción. La información de *comportamiento* solo entra por la ejecución real contra el PUT, que es precisamente lo que A no tiene.

**Consecuencia para C:** cada aserción que proponga el crítico pasa por **ambas** capas antes de aceptarse — compile-repair (validez sintáctica) y behavior repair (anclaje semántico) — simétrico a lo que ya ocurre con los tests generados en las rondas de B. No cambia el diseño de §3.4; lo confirma.

### 2.3 D6.3 — Política de medición de A: el invariante de regresión primero

`classify_mutant` cuenta como KILLED cualquier `ASSERT_FAIL`. Una aserción de A fácticamente errónea (el tipo de error que behavior repair corrige en B/C — p. ej. el `assertFalse(isNumber("-"))` que el modelo real escribió espontáneamente en B) fallaría contra el PUT prístino **y contra casi todos los mutantes** → kills espurios → MS de A inflado e ininterpretable.

Protocolo de medición de A:
1. Ejecutar la suite de A contra el **PUT prístino**. Cada método `@Test` que falle ahí viola el invariante de regresión.
2. Reportar la **tasa de violación** (`n_invalid / n_tests`) como métrica de primera clase: cuantifica directamente qué aporta el behavior repair (la delta A→B en el plano de corrección).
3. Medir MS **solo con los tests válidos** (los que pasan contra el prístino). Se reporta también el MS crudo sin filtrar, marcado como no interpretable, para transparencia.

Predicción derivable antes de correr (se registra aquí, se confirma empíricamente): si el `round_0/response.java` de B coincide con su IUT reparado (todas las acciones KEEP en round 0), entonces A ≡ round-0 de B y su MS esperado es 0.7500 con 0 violaciones. La verificación de esa coincidencia contra los artefactos persistidos de B es parte del análisis, no se asume.

---

## 3. Diseño de C — el agente crítico

### 3.1 Barrera de aislamiento por arquitectura de módulos, no por disciplina de prompt

La garantía no es "recordar no incluir" datos prohibidos: es que la función que construye el contexto del crítico **no tiene acceso** a ellos.

```python
# mutap_java/critic_agent.py  (módulo nuevo, función pura, host-testable)
def build_critic_context(
    focal_method_source: str,     # el método focal (mismo method_body del tronco)
    focal_method_signature: str,  # method_statement del RepoData
    current_assertions: str,      # texto de los @Test actuales de la suite
) -> str: ...

def parse_assessment(raw_json: str) -> CriticAssessment: ...
```

Reglas del módulo, verificadas por tripwires (§6.1), no solo declaradas:
- `critic_agent.py` **no importa** `mutation`, `mutation_score`, `surefire`, `maven`, `sandbox` ni `behavior_repair`. Sus únicas entradas son los tres strings de la firma. Pasarle algo más en el futuro exige cambiar una firma tipada — un cambio visible en revisión, no un descuido silencioso de prompt.
- El bucle de C (§3.4) tampoco importa `mutation_score`: la medición vive fuera (§4).

**Matiz sobre "aserciones ya corregidas" (fijado aquí para que la inspección manual tenga criterio):** el texto de una aserción reparada (p. ej. `assertTrue(isNumber("-"))` tras un FLIP) contiene literales concretos — eso es **estado legítimo de la suite**, lo mismo que vería un revisor humano leyendo el archivo de test. Lo prohibido es la **procedencia de ejecución**: qué acción se aplicó (KEEP/FLIP/REWRITE/DISCARD), los valores expected/actual observados, veredictos, logs, y todo lo relativo a mutantes. La frontera operativa: *el crítico ve exactamente lo que hay en el archivo de test final más el método focal, y nada más*.

### 3.2 Prompt del crítico: v1 congelado, tres juicios no negociables

`mutap_java/critic_prompt_v1.txt` (inglés — convención load-bearing del proyecto), congelado **antes** del piloto, con su SHA-256 registrado en el `meta.json` de cada corrida. Pide exactamente tres juicios:

1. **Cobertura de postcondiciones** — qué efectos observables promete el método (firma, nombre, javadoc si existe) y cuáles no verifica ninguna aserción actual.
2. **Casos límite del dominio** — dadas las entradas, qué fronteras (nulos, vacíos, extremos, transiciones de rama visibles en el código) no están ejercitadas.
3. **Fuerza discriminativa** — qué aserción actual es trivial frente a la semántica del método (no distinguiría un comportamiento correcto de uno incorrecto).

Regla de versionado (Decisión 3 del protocolo): cualquier cambio tras el piloto es un `critic_prompt_v2.txt` explícito con su porqué documentado, **nunca** una edición silenciosa — y reinicia el piloto. Precedente que motiva la regla: la sensibilidad al prompt quedó demostrada empíricamente en §5.2.1 del informe de evidencia.

### 3.3 D6.4 — Salida estructurada (JSON por `format` de Ollama), no prosa + regex

El informe de evidencia señaló la extracción por regex de bloques ```` ```java ```` como la parte más frágil heredada de las fuentes, y dejó la salida estructurada de Ollama como "mejora identificada y no adoptada" en B. Para C — pieza nueva, sin deuda de fidelidad a MuTAP/ChatTester — no hay razón para heredar esa fragilidad:

```json
{"assessment": [
  {"dimension": "postcondition | edge_case | discriminative_strength",
   "issue": "descripción breve del hueco",
   "new_or_revised_assertion": "código Java de la aserción"}
]}
```

`assessment: []` significa "no propongo cambios" (parada natural, §3.4).

Implementación **aditiva** en `llm.py`: `OllamaLLM` gana `complete_structured(system, user, schema) -> str` (el parámetro `format` de la API de Ollama con el JSON-schema); el `complete()` existente **no cambia** — B queda intacto, cero riesgo de regresión. `LoggingLLM` registra también estas llamadas en el mismo formato (campo `kind: "structured"`).

Asimetría aceptada y documentada (§8): el canal de transporte de la respuesta difiere entre las rondas de B (regex) y las de C (estructurado). Afecta a cómo se *extrae* la propuesta, no a qué señal *razona* el modelo; se acepta porque la alternativa (regex también en C) heredaría a la pieza nueva la fragilidad ya diagnosticada.

### 3.4 El bucle de C (`critic_loop.py`): la misma forma que `run_loop`, cambiando solo la fuente de la señal

Módulo nuevo (patrón `gate_f5_repair`: no se ramifica el `orchestrator.py` verificado). Reutiliza sin modificar: `shell.render_shell/inject`, `subject.*_path`, `maven.compile_only`, `orchestrator.compile_repair`, `orchestrator.extract_method/rename_test_method` (round 0), `behavior_repair.repair`, `ws.commit/reset`.

Estructura por ronda (espejo de B):

```
B:  tomar superviviente no usado → inyectarlo en el prompt → LLM escribe test
    → compile-repair → behavior repair vs PUT prístino → añadir a la suite → re-medir
C:  invocar crítico sobre (método focal, aserciones actuales) → aserciones propuestas
    → envolver en @Test test_critic_round_i → compile-repair → behavior repair vs
    PUT prístino → añadir a la suite → (SIN re-medición: C no ve MS)
```

- **El mismo behavior repair sobre cada propuesta del crítico, antes de aceptarla.** Una aserción semánticamente bien intencionada pero fácticamente incorrecta — el mismo tipo de error que B demostró corregir orgánicamente — se corrige o descarta igual que en B. La garantía del invariante de regresión es **constante** entre B y C; no se confía ciegamente en el crítico.
- **D6.5 — Append-only:** las aserciones propuestas (incluidas las "revisadas" por fuerza discriminativa) se **añaden** como método nuevo; nunca se borra ni edita un `@Test` existente. Una aserción trivial que pasa contra el prístino es inofensiva; borrarla podría bajar MS y rompería la propiedad `killed(i) ⊇ killed(i-1)` que B verifica. La forma de crecimiento de la suite queda idéntica entre B y C.
- **Paradas** (análogos explícitos, mismo rigor que `StopReason` de B):
  - `CRITIC_NO_PROPOSALS` — `assessment: []`. Análogo de `NO_UNUSED_SURVIVORS`: la señal se agotó.
  - `CRITIC_FIXPOINT` — el crítico propuso, pero nada sobrevivió al tronco (no compiló tras el presupuesto, o behavior repair lo descartó todo). Con `temperature=0` y estado de suite sin cambio, la siguiente llamada sería idéntica → iterar sería repetir. El determinismo (verificado 3/3 en B) es lo que justifica parar aquí.
  - `ROUND_BUDGET` — `r_max = 10`, idéntico a B.
  - `CRITIC_PARSE_ERROR` — la respuesta del crítico no es JSON válido o no respeta el esquema. Añadido en implementación siguiendo el patrón de degradación visible de D4.4: un crítico roto queda registrado como tal en los resultados, **nunca** se confunde con "no propuso nada" (que es un resultado científicamente distinto).
  - Asimetría inevitable: B puede parar por `MS_100`; C no puede saberlo (no ve MS). Si C alcanzara la suite perfecta seguiría hasta fixpoint/no-proposals. Esto solo puede *alargar* C, nunca favorecer su MS — se documenta, no se corrige.
- **Sin MS dentro del bucle:** el módulo no importa `mutation_score`. La medición es un paso posterior separado (§4).

### 3.5 Registro por corrida (Decisión 4 del protocolo: tasa de intervención)

- `critic_calls.jsonl` — análogo de `llm_calls.jsonl` (prompt completo, respuesta JSON cruda, tiempo) más, por ronda: `n_proposals` (aserciones propuestas), `n_accepted` (las que sobrevivieron a compile-repair + behavior repair), `dimensions` (lista). De aquí sale la tasa de intervención (§5.3).
- `rounds.jsonl` — mismo esqueleto de registro por ronda que B (qué se propuso, qué se aceptó, qué descartó el behavior repair y por qué).
- `meta.json` — añade `critic_prompt_version`, `critic_prompt_sha256`, además de los campos existentes (sujeto, modelo, timestamps).
- `critic_audit.md` — generado automáticamente al final de la corrida: una entrada por intervención con dimensión, issue textual, aserción propuesta y qué hizo el tronco con ella. Es el documento sobre el que se ejecuta la inspección manual (§5).

---

## 4. Medición común post-hoc y anti-circularidad estructural

**El conjunto-señal congelado es el instrumento de medición de las tres condiciones, y señal de fortalecimiento solo en B.** C y A jamás lo reciben (garantizado por arquitectura, §3.1) — C se evalúa sobre mutantes que nunca vio. Esa es la anti-circularidad: estructural, no prometida.

- Módulo compartido `measure_suite.py` (o función en un módulo existente sin tocar su API): toma una suite final + el conjunto-señal (regenerado deterministamente con el mismo mutador — determinismo ya verificado; los mutantes se localizan por `(operator, line, mutated)`, no por id, como en todo el proyecto) y produce `per_mutant` + MS. Lo usan A y C; B ya tiene su `final_measure` en las corridas existentes.
- **Invariante de regresión verificado para las tres condiciones:** la suite final debe pasar contra el PUT prístino. En B/C lo garantiza el behavior repair (y se re-verifica); en A es el filtro de §2.3.
- La comparación B/C usa además el **presupuesto realizado**: rondas efectivas y número total de llamadas al LLM por condición (B las tiene en sus `llm_calls.jsonl`).

---

## 5. Validez de constructo: protocolo de inspección manual del investigador

### 5.1 Material

El `critic_audit.md` de cada corrida (§3.5). En `isNumber` el volumen esperado es pequeño (B usó 5 rondas de aumento): se leen **todas** las intervenciones, no una muestra.

### 5.2 Rúbrica de clasificación (por intervención)

| Código | Clase | Criterio |
|---|---|---|
| **S** | Semántica | El `issue` razona sobre propósito, postcondiciones, fronteras del dominio o trivialidad de aserciones — sin referencia a ejecución ni mutación |
| **V** | Fuga de valores | El `issue` menciona valores observados de ejecución ("the actual output is…", expected/actual, comportamiento visto al correr) |
| **M** | Forma-de-mutante | El `issue` razona en términos de versiones mutadas/operadores cambiados ("the mutated version…", "if `==` were `>=`…") |

**Criterio de validez de constructo: 100 % S.** Una sola intervención V o M invalida la corrida como evidencia de señal puramente semántica y dispara auditoría de la barrera (¿por dónde entró? — si el contexto era limpio, es el modelo *imaginando* mutantes, lo cual se documenta como hallazgo distinto: no es fuga, pero sí contamina el constructo y exige revisar la redacción del prompt v1 → v2).

### 5.3 Tasa de intervención como diagnóstico anti-circularidad

Interpretación pre-registrada de `n_proposals`/`n_accepted` por ronda:
- **≈ 0 desde la ronda 1** → C colapsa a A (el crítico no aporta señal); el contraste B/C queda vacío y se reporta así.
- **Máxima y uniforme en todas las rondas, sin converger** → sospechoso de ruido (proponer por proponer); se cruza con la rúbrica: si además las propuestas repiten clases de equivalencia ya cubiertas, la señal es aparente, no real.
- **Decreciente hasta parada natural** → comportamiento esperable de una señal genuina que se agota.

### 5.4 La pregunta m014/m027, con sus lecturas fijadas antes de correr

Contexto (informe §5.2/§5.2.1): en B, `m014` (`charAt(0) < '-'`) y `m027` (`c >= '.'`) sobrevivieron aun mostrados; con pista ordinal genérica, `m027` murió y `m014` no.

| Resultado de C | Lectura pre-registrada |
|---|---|
| Mata ambos | El razonamiento semántico explícito cubre lo que la señal de mutantes no elicitó — el resultado fuerte a favor de C |
| Mata `m027`, no `m014` | Replica el patrón de B+pista: la brecha direccional-ordinal de `m014` es robusta a ambas señales → límite del modelo, no de la señal |
| Mata `m014`, no `m027` | Patrón cruzado: las dos señales elicitan razonamientos distintos y complementarios — argumento para señales híbridas, no para sustituir |
| No mata ninguno | La señal semántica no compensa: el mutante mostrado sigue siendo mejor elicitador aun cuando falla |

**Nota de honestidad interpretativa:** C no necesita "razonar sobre el mutante" para matarlo — esa es precisamente su hipótesis. Un caso límite genérico (una letra dentro de la cadena; un primer carácter no-dígito seguido de dígitos) mata `m027`/`m014` por pura cobertura de fronteras del dominio. La inspección registra *qué razonamiento* (columna `issue`) produjo el input asesino: si es de frontera de dominio (S), es exactamente el mecanismo que C postula; solo si es V/M hay problema de constructo.

---

## 6. Compuertas y verificación (el patrón del proyecto: determinista primero, real después)

### 6.1 Unit host-only nuevos (sin Maven, sin red)

- `critic_agent`: construcción de contexto pura (el contexto producido es exactamente plantilla + los tres argumentos, nada más — test de centinela: se verifica la ausencia de todo token que no venga de las entradas); parser del JSON (assessment válido, vacío, malformado); **tripwire de aislamiento** — inspección del AST de imports del módulo: la lista de imports permitidos es cerrada, el test falla si aparece `mutation`, `mutation_score`, `surefire`, `maven`, `sandbox` o `behavior_repair`.
- `critic_loop` (lógica pura): transiciones de parada (`CRITIC_NO_PROPOSALS`, `CRITIC_FIXPOINT`, `ROUND_BUDGET`, `CRITIC_PARSE_ERROR`), append-only, contadores de intervención.
- `llm` extendido: `complete_structured` con un doble; `complete` existente sin cambios (regresión).

### 6.2 `GATE-F6-CRITIC` — el bucle C completo con crítico guionizado

`ScriptedCritic` (doble determinista, análogo de `ScriptedLLM`): assessments enlatados por ronda. Guion mínimo que ejercita cada rama:
- Ronda 1: propone 2 aserciones válidas → ambas aceptadas, suite crece.
- Ronda 2: propone 1 aserción fácticamente errónea → behavior repair la corrige (FLIP/REWRITE) o descarta — verifica que el tronco protege a C igual que a B.
- Ronda 3: `assessment: []` → `CRITIC_NO_PROPOSALS`.
- Medición post-hoc con `measure_suite` sobre el conjunto-señal → verifica el plumbing completo de §4 (el gate sí usa mutantes: **para medir**, nunca dentro del bucle — exactamente la separación que el diseño exige).

Chequeos adicionales del gate: `critic_calls.jsonl`/`rounds.jsonl`/`critic_audit.md` bien formados; hash del prompt en `meta.json`; invariante de regresión de la suite final.

### 6.3 Compuerta de A

Pequeña y puede vivir en el mismo gate: con `FixtureLLM` y un fixture que incluye a propósito una aserción fácticamente errónea → el filtro del invariante (§2.3) la detecta, la excluye de la medición y reporta la tasa de violación.

### 6.4 Regresión

Las 5 compuertas existentes + unit (149 chequeos) siguen verdes tras la extensión de `llm.py` — que es aditiva por diseño, así que cualquier rojo aquí es un error de implementación, no un trade-off.

---

## 7. Corridas reales: orden de ejecución y protocolo

1. **Implementar + compuertas** (todo determinista, sin LLM real, sin coste).
2. **Piloto C** sobre `isNumber`: **una** corrida real → inspección manual completa (rúbrica §5.2) **antes** de las repeticiones. Si v1 del prompt produce fugas V/M, JSON inutilizable o colapso a A → `critic_prompt_v2.txt` explícito, motivo documentado, piloto reiniciado. Esto es calibración pre-registrada del instrumento nuevo — legítima porque ocurre antes de recoger los datos definitivos y queda versionada; lo ilegítimo sería editar el prompt a mitad de las repeticiones.
3. **≥3 repeticiones de A** y **≥3 repeticiones de C** sobre `isNumber` (práctica de las fuentes, ya aplicada en B). Con `temperature=0` se esperan idénticas, como en B; si no lo son, eso es un hallazgo en sí y se reporta.
4. **`MapUtils.toString` como secundario** (barato: pocas llamadas): bajo poder informativo para MS (B ya dio 1.0 en ronda 0, A previsiblemente igual), pero útil como control de sensatez del crítico — en un método simple con la suite ya correcta, *no proponer casi nada* es la respuesta correcta; una tasa de intervención alta ahí es evidencia de ruido (§5.3).
5. **Análisis + informe comparativo**: documento nuevo `docs/INFORME_ABLACION_ABC.md` (el informe de evidencia está cerrado y auto-contenido; el nuevo lo referencia, no lo reabre). Toda cifra citada se verifica contra los artefactos crudos antes de escribirse — regla vigente del proyecto.

Comandos (`entrypoint.sh`): `run-a-real`, `run-c-real`, `gate-f6-critic`; sujeto por `-e MUTAP_SUBJECT/CLASS/METHOD` como en `run-f4-real`. Artefactos: `out/a-real/<Clase>_<Método>/<ts>/` y `out/c-real/<Clase>_<Método>/<ts>/`, mismo esqueleto que `f4-real` más los archivos de §3.5.

Coste estimado por corrida real: A ≈ 1–3 llamadas LLM + 1 medición completa del conjunto-señal (la medición es lo caro: ~27 × ciclo Maven en isNumber, como una ronda-0 de B). C ≈ 1 llamada inicial + por ronda 1 llamada de crítico (+ reintentos de compile-repair) + behavior repair; medición completa solo al final — **más barata que B en mediciones** (B re-mide supervivientes cada ronda), lo cual también se reporta como propiedad de la condición.

---

## 8. Amenazas a la validez de C, pre-registradas

| Amenaza | Detalle | Mitigación / postura |
|---|---|---|
| Crítico y generador son el mismo modelo base | Self-critique: un modelo que no completa el razonamiento ordinal escribiendo tests podría no completarlo criticando. Un C débil puede reflejar eso, no la debilidad de la *idea* de señal semántica | Se reporta como límite del montaje; el diseño de un crítico con modelo distinto queda como extensión identificada, no se hace en F6 |
| `critic_prompt_v1` es nuestro, sin fuente que lo respalde | A diferencia de los prompts de B (fieles a MuTAP), la fuerza de C depende de nuestra ingeniería de prompt — simétrico al hallazgo §5.2.1 (la señal de B también resultó prompt-dependiente) | Congelamiento + hash + regla v2 explícita + piloto con inspección antes de los datos definitivos |
| Canal de extracción distinto en las rondas (regex en B, estructurado en C) | Variable de transporte no controlada entre condiciones | Aceptada y documentada (§3.3): afecta al transporte, no a la señal razonada; la alternativa heredaría una fragilidad ya diagnosticada a la pieza nueva |
| Presupuesto realizado asimétrico | B paró a 5 rondas por agotamiento; C puede parar antes o después con el mismo `r_max` | Se reporta el presupuesto realizado (rondas + llamadas) junto al MS, nunca MS solo |
| A hereda el prompt inicial zero-shot (D6.1) | La "A few-shot" descrita no es la implementada | Decisión explícita a validar antes de implementar; el porqué queda en §2.1 |

---

## 9. Resumen de decisiones (validadas 2026-07-27, implementación autorizada)

| # | Decisión | Estado |
|---|---|---|
| D6.1 | Prompt inicial zero-shot (el del tronco) para las tres condiciones, no few-shot | **Validada** — el few-shot de las fuentes era una muleta para modelos no instruction-tuned; trasplantarlo contaminaría el generador común (§2.1) |
| D6.2 | Tres capas: compile-repair constante en A/B/C; behavior repair como frontera A↔(B,C); señal como única variable B↔C | **Validada** — con nota de validez: los errores de compilación son sintácticos y no filtran el valor correcto de una aserción (§2.2) |
| D6.3 | Medición de A: filtro por invariante de regresión + tasa de violación como métrica | **Validada** — sin él, el MS de A está inflado con kills espurios |
| D6.4 | Salida estructurada (Ollama `format`) para el crítico; extensión aditiva de `llm.py`; B intacto | **Validada** — la pieza nueva no hereda la fragilidad diagnosticada |
| D6.5 | Append-only: el crítico añade aserciones, nunca borra/edita las existentes | **Validada** — preserva `killed(i) ⊇ killed(i-1)` y la comparabilidad con B |
| D6.6 | Paradas de C: `CRITIC_NO_PROPOSALS` / `CRITIC_FIXPOINT` / `ROUND_BUDGET(10)` | **Validada** — análogos explícitos de las de B, fixpoint justificado por el determinismo |
| D6.7 | B no se re-corre: sus 3 repeticiones existentes son los datos de B | **Validada** — mismo conjunto-señal (mutador determinista), mismas condiciones |
| D6.8 | Informe comparativo en documento nuevo (`docs/INFORME_ABLACION_ABC.md`) | **Validada** — el informe de evidencia queda cerrado |

---

## 10. Estado de implementación (ejecutado el 2026-07-27)

Las secciones 1-9 planifican F6; esta narra qué se construyó y qué quedó verificado. **Lo implementado son las condiciones A y C y su instrumentación; las corridas reales con modelo (§7 pasos 2-5) son el paso siguiente y aún no se han hecho.**

| Pieza | Archivo | Rol |
|---|---|---|
| Crítico (función pura, aislada) | `mutap_java/critic_agent.py` | `build_critic_context` / `parse_assessment` / `wrap_as_test_method` + esquema JSON. **No importa nada de ejecución ni mutación** |
| Prompt congelado | `mutap_java/critic_prompt_v1.txt` | v1, SHA-256 registrado en cada `meta.json` |
| Bucle de C | `mutap_java/critic_loop.py` | Misma forma que `run_loop`, señal distinta; genera `critic_calls.jsonl`, `rounds.jsonl` y `critic_audit.md` |
| Medición post-hoc | `mutap_java/measure_suite.py` | Conjunto-señal congelado + invariante de regresión + filtro D6.3 con tasa de violación |
| Puntos de entrada | `mutap_java/run_a.py`, `run_c.py` | Comandos `run-a-real`, `run-c-real` |
| Compuerta | `mutap_java/gate_f6_critic.py` | Comando `gate-f6-critic` |
| Salida estructurada | `mutap_java/llm.py` | `StructuredLLM` (protocolo nuevo), `OllamaLLM.complete_structured` vía `format`, `ScriptedCritic`, `LoggingLLM` con `kind: text\|structured` |

**Verificación:**
- **`GATE-F6-CRITIC PASS (20/20)`** al primer intento, contra `Strings.isNumber` real con Maven. Confirma en datos, no por argumento: el bucle recorre 3 rondas de crítico y para por `CRITIC_NO_PROPOSALS`; las 2 propuestas fácticamente ciertas de la ronda 1 se conservan (KEEP); **la propuesta fácticamente FALSA de la ronda 2 (`assertTrue(isNumber("xyz"))`) no se acepta a ciegas — el behavior repair la voltea a `assertFalse` (FLIP)**, que es exactamente la protección que el tronco debe dar a C igual que a B; la suite final compila y **pasa contra el PUT prístino** (invariante de regresión); el MS se calcula post-hoc sobre el conjunto-señal congelado (0.7778 con el doble de fixtures); y el filtro D6.3 detecta y excluye una aserción que viola el invariante.
- **Aislamiento verificado mecánicamente**, no prometido: `tests/test_critic_agent.py` inspecciona el AST de imports de `critic_agent.py` contra una lista negra (`mutation`, `mutation_score`, `surefire`, `maven`, `sandbox`, `behavior_repair`, `measure_suite`, `orchestrator`) y comprueba además que `critic_loop.py` no importa `mutation`/`mutation_score`. Cruzar la barrera es un test en rojo, no un descuido de revisión.
- **55 chequeos unitarios nuevos** (27 de `critic_agent` + 28 de `critic_loop`), host-only, sin Maven ni red.
- **Sin regresión:** unit (197 chequeos, 12 suites) y las 5 compuertas previas (F1 10/10, F2 8/8, F3 10/10, F4 10/10, F5-repair 9/9) siguen verdes con la extensión de `llm.py` activa — que es aditiva por diseño, así que esto confirma que B quedó intacto.

Añadido sobre el plan durante la implementación: la parada `CRITIC_PARSE_ERROR` (§3.4) y el registro de propuestas rechazadas por inutilizables (`rejected` en `rounds.jsonl`), ambos por el mismo criterio de degradación visible.

### 10.1 Ejecución de las corridas reales — qué encontró el piloto

El piloto de §7 cumplió exactamente su función: encontró **dos modos de fallo** que habrían producido conclusiones falsas, ambos en el bucle de C (el prompt nunca se tocó, sigue en v1).

1. **C no tenía regla de no-reutilización.** Re-proponía aserciones ya presentes y gastaba su presupuesto en ellas (`assertFalse(isNumber("123 "))` acabó 7 veces en la suite), con una tasa de intervención de 1.0 que parecía sana. Es una asimetría frente a B, que sí prohíbe reutilizar una señal (D4.3). El arreglo **bajó** el puntaje de C (0.8519 → 0.8148): las muertes extra venían de que el bucle perturbaba su propio prompt con métodos redundantes.
2. **Colisión posterior al reparo.** Una propuesta textualmente nueva puede convertirse, tras un `FLIP` del behavior repair, en texto ya presente. Se cerró con `CRITIC_REDUNDANT_AFTER_REPAIR` y la repetición afectada se re-corrió completa.

Ambos mecanismos quedan reproducidos de forma determinista en `gate_f6_critic.py`, que pasó de 20/20 a **24/24** chequeos.

**Hallazgo no anticipado por el plan:** la salida estructurada (D6.4) **no es reproducible entre cargas del modelo**, aislado con un control de una sola variable (mismo prompt, mismas descargas forzadas: la ruta estructurada divergió, la de texto plano no). Esto invalida la expectativa de §2.1 de que C sería determinista como B, y convierte las ≥3 repeticiones en genuinamente necesarias. Documentado en [INFORME_ABLACION_ABC.md §5](docs/INFORME_ABLACION_ABC.md).

**Validez de constructo: criterio cumplido.** 39/39 intervenciones clasificadas como **S**; cero fugas de valores de ejecución, cero razonamiento en forma de mutante.

---

*F6 planificada el 2026-07-27 a partir de la definición A/B/C del usuario, del código real del tronco (`orchestrator.run_loop`, `behavior_repair`, `prompts.py`, `llm.py`, `mutation_score`) y de los hallazgos del informe de evidencia (§5.2.1: sensibilidad al prompt; §7: salida estructurada como mejora identificada). Las ocho decisiones fueron revisadas y validadas el mismo día; D6.1 y D6.2 se reescribieron con la fundamentación aportada en esa revisión (el few-shot como muleta de una generación de modelos ya superada; las tres capas de refinamiento con su nota de validez). Implementación autorizada tras esa revisión.*
