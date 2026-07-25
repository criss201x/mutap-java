# Fase 4 — El bucle de prompt augmentation: plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §6.3 y §7 (fila F4 del §12), continuación de [FASE_3_REPARACION.md](FASE_3_REPARACION.md). Fija el diseño del **orquestador (Algoritmo 1 de MuTAP)** — la pieza que MuTAP nunca publicó como código ejecutable — y del **prompt aumentado con mutantes supervivientes**. Las secciones 1-10 **planifican** F4; la sección 11 narra **la ejecución real** (2026-07-24) con el doble guionizado.

**Compuerta de salida de F4** (del plan general): corrida end-to-end sobre `isNumber` con `rounds.jsonl` completo y prompts trazados — **evidencia de los patrones de verificación 2 y 3**. **Estado: `GATE-F4 PASS (10/10)`, primer intento real; la trayectoria de rondas coincidió exacta con la predicción de §8** — ver §11.

---

## 1. Objetivo y alcance

**Qué construye F4:** el ciclo completo que cierra el experimento. Con F1 (arnés), F2 (conjunto-señal + MS) y F3 (behavior repair) ya en verde, F4 los cose: genera un test inicial, lo refina, mide el MS, y **mientras queden mutantes supervivientes sin usar**, toma uno, lo inyecta en el prompt, obtiene un test nuevo, lo refina igual que al inicial, lo añade a la suite y vuelve a medir.

**Dentro del alcance:**
- Plantillas de prompt (inicial y aumentado) — §4.
- Orquestador con las condiciones de parada del Alg. 5 (línea 8) — §5.
- `rounds.jsonl`: evidencia por ronda (mutante usado, kills nuevos, MS) — §6.
- `ScriptedLLM`: doble determinista multi-turno para construir y compuertar sin coste — §7.
- Re-medición incremental del MS con justificación de monotonía — §5.3.
- Compile-repair acotado (retry con el error del compilador) — D4.4.

**Fuera del alcance:**
- La corrida con LLM real → cierre de F4 / F5 (ver D4.1: **es el momento en que hay que definir el modelo**).
- Minimización greedy (Alg. 6) → F6.
- Segundo sujeto (`MapUtils.toString`) → F5.

---

## 2. Decisiones de F4

### D4.1 — Doble guionizado para construir; LLM real solo para la corrida de verificación

F4 verifica dos cosas de naturaleza distinta:

1. **La maquinaria del bucle** (selección del mutante, prompt, refinamiento del AUT, re-medición, parada, logging). Es fontanería determinista: se construye y compuerta con un **`ScriptedLLM`** (§7), gratis, reproducible y sin red. Depurar un bucle de realimentación contra un modelo no determinista y de pago sería lento y ruidoso.
2. **La afirmación científica** (patrón 3 genuino): que un modelo **real**, al ver un mutante superviviente, escriba un test que lo mate. Eso exige el LLM real.

**Por tanto: el modelo se define al cerrar F4**, para la corrida real, no antes. Propiedad que hace válido este orden: el conjunto-señal está **congelado** (F2) y la fontanería queda probada con el doble, así que al enchufar el modelo real **la única variable que cambia es la calidad de los tests generados** — justo lo que el experimento quiere aislar.

Lo que hará falta en ese momento: proveedor + ID exacto del modelo; cómo se entrega la API key (variable de entorno, nunca al repo — `LLM_API_KEY` ya está cableado en el compose desde F0); y si es API hospedada o endpoint local (el compose ya tiene el servicio `llm` comentado y la red `mutap-net` lista). Nota operativa: hoy Maven corre `-o` (offline); la llamada al LLM necesita salida de red, que la red del compose permite — se verifica al cablear.

### D4.2 — El AUT pasa por el MISMO refinamiento que el IUT (la sutileza que hace funcionar el mecanismo)

Cada test nuevo generado a partir de un mutante (AUT) se somete a **behavior repair contra el PUT ORIGINAL** (F3), no contra el mutante. Esto re-ancla sus valores esperados a la salida real del PUT, de modo que el AUT **pasa sobre el original** y (si apunta bien) **falla sobre el mutante** — lo mata sin volverse tautológico respecto al mutante. Es literalmente la línea 5 del Alg. 5 de MuTAP (`fixed_AUT ← Refining(raw_AUT, PUT)`) y el punto donde F3 se paga sola.

### D4.3 — Un mutante por ronda, marcado como usado; conjunto-señal congelado

Fidelidad a MuTAP §3.4: **un solo** mutante superviviente por iteración (no todos juntos), porque (a) un test nuevo a veces mata varios de golpe y (b) el prompt tiene límite de contexto. Cada mutante se usa **una sola vez** como semilla (`used`), aunque siga vivo después. El conjunto-señal de F2 no se regenera nunca, lo que hace los conjuntos `killed` comparables ronda a ronda — requisito del patrón 3.

### D4.4 — Compile-repair acotado, no la maquinaria estructurada completa de ChatTester

F1 dejó el parsing estructurado de errores de compilación para F4. Se implementa la **esencia** del mecanismo de ChatTester (el error del compilador se convierte en prompt) con un retry acotado: si el test generado no compila, se re-prompta ≤N veces incluyendo el texto del error; si sigue sin compilar, ese AUT se descarta (persistiendo el error) y el bucle sigue con el próximo mutante. **No** se porta el `Code Analyzer` completo (extracción de API pública vía `PublicInfo_collection`), que además vive en el árbol de terceros.

**Robustez al cambiar de sujeto (por qué esta simplificación no debilita la solución).** Es una propiedad estructural, no una suerte de los dos sujetos elegidos:

1. **Solidez desacoplada de potencia.** El compile-repair solo afecta *cuántos* mutantes se matan (completitud), nunca *si un veredicto es correcto* (solidez). Un AUT que no compila se **descarta** → no puede producir un kill erróneo; y todo AUT que entra a la suite fue reparado contra el **PUT original** (D4.2), así que pasa sobre el original por construcción, y el MS se mide contra el conjunto-señal **congelado** con el criterio de 3 vías. Debilitar el compile-repair solo puede **bajar el MS**, jamás corromper las conclusiones ni invalidar los tres patrones de verificación.
2. **Ambos sujetos están en el régimen fácil.** El Code Analyzer solo aporta potencia cuando el LLM debe referenciar API del proyecto que no puede adivinar (métodos de instancia con constructor no trivial, o parámetros de tipos propios del proyecto). `isNumber` (String→boolean) y `MapUtils.toString` (Map→String) son **estáticos sobre tipos primitivos/JDK** — verificado: el `Test_import` de RepoData de `MapUtils.toString` son solo `java.util.*` + la clase focal. El re-prompt con el error del compilador basta y sobra.
3. **Degradación grácil y visible.** Si un sujeto futuro cayera en el caso difícil, el síntoma (`cannot find symbol` repetido tras agotar los retries) queda **persistido** por AUT descartado → diagnosticable en la evidencia, no silencioso. Ese es el disparador explícito para portar el Code Analyzer en una v2, sin haber comprometido nada mientras tanto.

---

## 3. Los 7 supervivientes: qué puede y qué no puede lograr el bucle

Análisis del conjunto-señal congelado de F2 (razonado sobre `Strings.java:112-125`), que fija la **predicción** de la compuerta:

| Mutante | Mutación | ¿Matable? | Input asesino / justificación |
|---|---|---|---|
| **m014** | `charAt(0) != '-'` → `< '-'` | ✅ | `".5"` — `'.'`(46) > `'-'`(45): el original rechaza, el mutante procede y devuelve `true` |
| **m016** | `charAt(0) != '-'` → `> '-'` | ✅ | `"+123"` — `'+'`(43) < `'-'`(45): ídem |
| **m025** | `c == '.'` → `c <= '.'` | ✅ | `"1-2"` — trata `'-'` como punto decimal |
| **m027** | `c == '.'` → `c >= '.'` | ✅ | `"1a2"` — trata `'a'` como punto decimal |
| **m009** | `length() == 0` → `<= 0` | ❌ **equivalente** | `length()` nunca es negativo |
| **m019** | `i < length()` → `i != length()` | ❌ **equivalente** | `i` arranca en 1 e incrementa de 1 en 1 (el `continue` no salta el incremento); el string vacío ya retornó en L112, así que `i` siempre golpea `length` exacto |
| **m032** | `decimal == 1` → `>= 1` | ❌ **equivalente** | `decimal` nunca alcanza 2: el original ya retorna `false` en el segundo punto |

**Consecuencia — el techo del experimento:** MS parte de 20/27 ≈ **0.741** y puede subir como máximo a 24/27 ≈ **0.889**. **MS=100% es inalcanzable** por tres mutantes equivalentes individualmente justificados, así que el bucle terminará por **agotamiento de supervivientes no usados**, que es exactamente la otra condición de parada del Alg. 5 (línea 8). Esto no es un fallo: es el matiz que el plan maestro (§9) anticipó, y aquí queda cuantificado y explicado mutante por mutante — material directo para el informe final.

Además, 3 de 7 supervivientes (43%) no aportarán MS al usarse como semilla, consistente con el hallazgo del propio paper (hasta ~27% de los supervivientes no contribuyen).

---

## 4. Las plantillas de prompt

**Prompt inicial** (adaptado a chat y a Java; se abandona el truco de completado `def test():\n assert` de la era Codex, §10 del informe MuTAP):

```
# Class under test
{contexto: package, declaración de clase, campos, constructores}

# Focal method
{método focal}

# Instruction
Write a JUnit 4 test method for `{firma}`. Use only assertions
(assertTrue/assertFalse/assertEquals). Return only the test method,
enclosed in ``` ```.
```

**Prompt aumentado** (traducción fiel de `augmented_prompt.py:7-23` + estructura del Alg. 5 `CONCAT(initial_prompt, IUT, INS₃, SM, INS₄)`, corrigiendo el typo *"pervious"* del original — no es load-bearing):

```
{mismo contexto y método focal, SIN mutar}

# Current test method
{IUT + AUTs acumulados}

# Instruction
The previous test method cannot detect the change in the following code snippet
(a mutated version of the focal method):
```java
{mutated_method_src del mutante superviviente, del signal_set.json}
```
Generate a NEW JUnit 4 test method that detects the fault: it must fail on the
mutated version and pass on the original focal method.
Return only the test method, enclosed in ``` ```.
```

El `mutated_method_src` ya lo emite el mutador desde F2 (se previó exactamente para esto). Todos los prompts y respuestas se persisten por ronda (patrón `RepairProcess/*.txt` de ChatTester: trazabilidad total).

---

## 5. El orquestador (Algoritmo 1)

### 5.1 Pseudocódigo

```
setup:  open_subject → sandbox; cargar signal_set congelado (F2)
ronda 0:
    prompt inicial → LLM → test crudo
    test ← compile_repair(test)          # D4.4, acotado
    IUT  ← behavior_repair(test)         # F3, contra el PUT original
    suite ← [IUT]; commit del sandbox con la suite
    medir MS sobre TODO el conjunto-señal → killed/survived/problematic
    log ronda 0
bucle (i = 1, 2, ...):
    parar si: MS == 100%  ó  no quedan survived sin usar  ó  i > R_max
    SM ← siguiente superviviente no usado; marcar used
    prompt aumentado(SM) → LLM → AUT crudo
    AUT ← compile_repair → behavior_repair(AUT)     # D4.2: contra el PUT ORIGINAL
    si AUT inválido (no compila / todo descartado) → log ronda, continuar
    suite ← suite + AUT   (como @Test SEPARADO, ver 5.3)
    re-medir MS (incremental, 5.3)
    log ronda i: {mutante usado, kills nuevos, MS, acciones de reparación}
final: re-medición completa de consistencia (5.3) + teardown
```

### 5.2 Presupuestos y condiciones de parada

- Reintentos del prompt si la salida no contiene `assert` + el nombre focal: **≤10** (criterio §4.1.1 de MuTAP).
- Compile-repair: **≤2** re-prompts por generación (D4.4).
- `R_max`: **10** rondas (con 7 supervivientes, el agotamiento llega antes).
- Parada real esperada en este sujeto: **agotamiento de supervivientes no usados** (§3).

### 5.3 Re-medición incremental y su justificación

Medir los 27 mutantes en cada ronda costaría ~27 × 7 ≈ 190 invocaciones de Maven (>1 h). Se re-miden solo los **no-muertos** (survived + problematic), lo cual es **exacto, no una aproximación**, por monotonía:

> Los AUTs se añaden como métodos `@Test` **separados** (no como aserciones dentro del método existente). Los `@Test` de JUnit corren de forma independiente, así que un mutante que ya era `KILLED` por un `@Test` previo lo sigue siendo cuando se añaden tests nuevos: el `@Test` que lo mataba sigue ejecutándose igual. El conjunto `killed` solo puede crecer.

(Nota: un mutante `PROBLEMATIC` **sí** puede pasar a `KILLED` si un test nuevo falla por aserción sobre él antes de que otro reviente, así que los problemáticos también se re-miden.) Al terminar el bucle se hace **una re-medición completa** del conjunto-señal como chequeo de consistencia — barato (una vez) y valida empíricamente el argumento de monotonía.

---

## 6. `rounds.jsonl` — la evidencia de los patrones 2 y 3

Una línea por ronda:

```json
{"round": 2, "mutant_used": "m014", "mutant_mutation": "s.charAt(0) < '-'",
 "prompt_file": "prompts/round_2.txt", "raw_response_file": "responses/round_2.java",
 "aut_valid": true,
 "repairs": {"KEEP": 1, "FLIP": 0, "REWRITE": 0, "DISCARD": 0},
 "newly_killed": ["m014"],
 "killed": ["m002", "...", "m014"], "survived": ["m009", "m016", "..."],
 "problematic": ["m001", "..."], "ms": 0.7777777777777778}
```

- **Patrón 2** se lee de: `survived` no vacío en la ronda i, y el `prompt_file` de la ronda i+1 conteniendo el `mutated_method_src` de exactamente uno de esos IDs, marcado `used`.
- **Patrón 3** se lee de: la serie `ms` no decreciente con al menos un incremento estricto, y `killed(i) ⊇ killed(i-1)` (comprobable directamente porque el conjunto-señal está congelado).

---

## 7. `ScriptedLLM` — el doble determinista multi-turno

Extiende el patrón del `FixtureLLM` de F0 (ruteo por palabra clave en el prompt), pero con respuestas **distintas por ronda**, que es lo que el bucle necesita para poder demostrar el patrón 3 sin modelo real:

```python
class ScriptedLLM:
    """responses: lista de (clave_en_el_prompt, respuesta). La primera clave que
    aparezca en el prompt gana; si ninguna, se usa el fallback."""
```

Guion para la compuerta (claves = el texto mutado, que el prompt aumentado contiene literalmente):

| Clave en el prompt | Respuesta guionizada | Efecto esperado |
|---|---|---|
| (ninguna: prompt inicial) | el fixture semilla `isNumber.java` | MS = 0.741 |
| `s.charAt(0) < '-'` (m014) | test con `assertFalse(isNumber(".5"))` | mata m014 |
| `s.charAt(0) > '-'` (m016) | test con `assertFalse(isNumber("+123"))` | mata m016 |
| `c <= '.'` (m025) | test con `assertFalse(isNumber("1-2"))` | mata m025 |
| `c >= '.'` (m027) | test con `assertFalse(isNumber("1a2"))` | mata m027 |
| equivalentes (m009/m019/m032) | test redundante (p. ej. `assertTrue(isNumber("7"))`) | **no** mata nada: ejercita la ruta "este mutante no aportó" |

Las respuestas guionizadas para los equivalentes son deliberadas: verifican que el bucle maneja con elegancia una ronda que no mejora el MS (la marca `used` y sigue), que es el comportamiento que el paper reporta para ~27% de los supervivientes.

---

## 8. La compuerta F4

Dos capas, como en las fases anteriores:

**8a — unit tests host-only** (sin Maven): construcción del prompt aumentado (que contenga el `mutated_method_src` correcto), selección del siguiente superviviente no usado, condiciones de parada, y el `ScriptedLLM` (ruteo por clave).

**8b — compuerta real en contenedor** (`gate-f4`), con el guion de §7. Trayectoria **predicha** (orden de `pop` = orden del signal set):

| Ronda | Mutante usado | Efecto | MS |
|---|---|---|---|
| 0 | — (inicial) | — | 20/27 ≈ 0.741 |
| 1 | m009 (equivalente) | sin cambio | 0.741 |
| 2 | m014 | mata m014 | 21/27 ≈ 0.778 |
| 3 | m016 | mata m016 | 22/27 ≈ 0.815 |
| 4 | m019 (equivalente) | sin cambio | 0.815 |
| 5 | m025 | mata m025 | 23/27 ≈ 0.852 |
| 6 | m027 | mata m027 | 24/27 ≈ 0.889 |
| 7 | m032 (equivalente) | sin cambio | 0.889 |
| — | fin: sin supervivientes sin usar | | **0.889** |

| # | Chequeo de aceptación |
|---|---|
| 1 | La ronda 0 reproduce el MS de F2 (0.7407) — el bucle parte del estado conocido |
| 2 | **Patrón 2**: cada ronda i>0 tiene un `mutant_used` que estaba en `survived` de la ronda anterior, y su `mutated_method_src` aparece literalmente en el prompt persistido de esa ronda |
| 3 | Ningún mutante se usa dos veces como semilla |
| 4 | **Patrón 3**: la serie `ms` es no decreciente y tiene ≥1 incremento estricto |
| 5 | **Patrón 3 (fuerte)**: `killed(i) ⊇ killed(i-1)` en todas las rondas |
| 6 | Los 4 matables terminan en `killed`; los 3 equivalentes terminan en `survived` |
| 7 | MS final = 24/27; el bucle para por agotamiento (no por R_max ni por MS=100%) |
| 8 | La re-medición completa final coincide con la incremental (valida la monotonía de 5.3) |
| 9 | Host intacto; `out/f4-gate/<ts>/` con `rounds.jsonl`, prompts, respuestas crudas, suite final |
| 10 | No-regresión: gate-f1/f2/f3 siguen pasando |

---

## 9. Riesgos específicos de F4

| # | Riesgo | Mitigación |
|---|---|---|
| RF4-1 | Coste de pared del bucle (rondas × mutantes × Maven) | Re-medición incremental justificada por monotonía (5.3); conjunto-señal de 27; `-Dtest` + `-o` + sin `clean` (ya en `maven.py`) |
| RF4-2 | El argumento de monotonía falla si los AUTs se añaden como aserciones dentro del método existente en vez de como `@Test` separados | Se añaden **siempre** como `@Test` separados (5.3); el chequeo #8 lo valida empíricamente |
| RF4-3 | Colisión de nombres de método entre AUTs de rondas distintas | Nombre derivado de la ronda (`test_round_<i>`); renombrado al inyectar |
| RF4-4 | El behavior repair descarta todas las aserciones de un AUT → AUT vacío | `RepairResult.regenerate` (ya existe desde F3) → se registra la ronda como `aut_valid: false` y el bucle continúa |
| RF4-5 | Con LLM real, respuestas sin bloque ``` ``` o sin `assert` | Reintentos ≤10 (5.2) + el extractor de código; con el doble no aplica |
| RF4-6 | Con LLM real, un AUT que no compila bloquea la ronda | Compile-repair ≤2 y, si persiste, descartar el AUT y seguir (D4.4) |

---

## 10. Orden de implementación

1. `prompts.py` (inicial + aumentado) + unit test de construcción del prompt aumentado.
2. `ScriptedLLM` en `llm.py` + unit test de ruteo.
3. Lógica pura del bucle (selección del siguiente superviviente, parada, agregación de rondas) + unit tests host-only — **compuerta 8a**.
4. `orchestrator.py`: el bucle real, reusando `mutation_score.measure` (F2) y `behavior_repair.repair` (F3).
5. Compile-repair acotado (D4.4).
6. `gate_f4.py` + entrypoint (`gate-f4`); corrida real con el doble; afinar hasta pasar la tabla §8.
7. Actualizar este doc con la §11 de ejecución; commit **sin coautoría**.
8. **Avisar al usuario: momento de definir el LLM** para la corrida real (D4.1).

---

## 11. Detalles de implementación — qué se ejecutó realmente

Las secciones 1-10 son el plan; esta narra la ejecución (2026-07-24), con el mismo patrón que las fases anteriores.

### 11.1 Orden seguido y separación puro/impuro

Se siguió el §10: `prompts.py` + `ScriptedLLM` primero (con sus tests host-only), luego la **lógica pura del bucle** (`orchestrator.py`: `LoopState`, `next_survivor`, `should_stop`, los predicados de monotonía, y `compile_repair` con funciones inyectadas) con su test host-only de **25 chequeos** — todo verde **sin Maven** antes de escribir una línea del bucle real. Esto siguió disciplinadamente la filosofía del proyecto: la lógica de decisión (selección de mutante, parada, reintento del compile-repair, monotonía) es 100% testeable en el host; solo `run_loop` toca Maven, y reutiliza `mutation_score.measure` (F2) y `behavior_repair.repair` (F3) **sin modificarlos**.

### 11.2 El compile-repair (D4.4), implementado y testeable sin modelo

`compile_repair` se diseñó con `compile_fn`/`reprompt_fn` **inyectadas**, exactamente como el timeout de F1 se probó con `sleep`: la lógica de reintento acotado y la persistencia del error del compilador (la "degradación visible" que se le prometió al usuario) quedan verificadas host-only con dobles que fallan-luego-compilan, sin necesidad de un LLM que produzca errores de compilación reales. En el bucle real, `compile_fn` hace `maven.compile_only` de la suite candidata y `reprompt_fn` llama al LLM con el error. Con el doble guionizado (tests que compilan a la primera) el camino de reintento no se ejercita en la compuerta, pero su lógica sí quedó probada.

### 11.3 La disciplina del sandbox, el punto más delicado

El bucle intercala tres operaciones que mutan el árbol del sandbox: `compile_repair` (escribe la suite candidata), `behavior_repair` (inyecta una clase-sonda y se resetea), y la medición del MS (hace swap de cada mutante y se resetea). La invariante que lo hace correcto: **la suite se commitea** (`ws.commit`) tras aceptar cada AUT, de modo que se vuelve el punto de reset; el `ws.reset()` explícito tras `compile_repair` limpia el árbol sucio de los intentos de compilación; y la clase focal permanece **prístina** durante la generación/refinamiento (solo la medición hace swaps, y siempre resetea después). Así, cada AUT se repara contra el PUT original (D4.2) y cada medición corre la suite commiteada contra cada mutante. Funcionó a la primera.

### 11.4 Resultado: la predicción se cumplió exacta

```
GATE-F4 PASS (10/10 checks)   -- primer intento real
```

La trayectoria de rondas real coincidió **ronda a ronda** con la tabla §8, sin ajustar nada:

| Ronda | Mutante | Efecto real | MS real |
|---|---|---|---|
| 0 | inicial | 20 kills | 0.7407 |
| 1 | m009 (equiv.) | sin cambio | 0.7407 |
| 2 | m014 | mata m014 | 0.7778 |
| 3 | m016 | mata m016 | 0.8148 |
| 4 | m019 (equiv.) | sin cambio | 0.8148 |
| 5 | m025 | mata m025 | 0.8519 |
| 6 | m027 | mata m027 | 0.8889 |
| 7 | m032 (equiv.) | sin cambio | 0.8889 |
| — | parada: `NO_UNUSED_SURVIVORS` | | **0.8889 = 24/27** |

Los cuatro inputs asesinos razonados en §3 mataron a su mutante y **pasaron sobre el original** (así que el behavior repair los conservó tal cual: `KEEP`), los tres equivalentes no aportaron nada, y el bucle paró por agotamiento de supervivientes — no por `R_max` ni por MS=100%. El chequeo #8 confirmó que la **medición incremental coincide con la re-medición completa final**, validando empíricamente el argumento de monotonía de §5.3 (los AUTs como `@Test` separados nunca revivieron un mutante muerto). Los tres patrones de verificación del experimento quedan demostrados end-to-end con el doble.

Host verificado intacto tras la corrida. Evidencia real congelada en `mutap_java/tests/fixtures/loop/` (el `rounds.jsonl` es la prueba directa de los patrones 2 y 3).

### 11.5 Detalle cosmético conocido

La suite final tiene `import org.junit.Test;` **duplicado** (lo aportan tanto `render_shell` como el `test_import` de RepoData). Es legal en Java (compiló y corrió sin problema); se puede deduplicar en `shell.py` como pulido en F5, no afecta la corrida.

### 11.6 Ficheros nuevos de esta fase

```
mutap_java/
  prompts.py                  (prompt inicial + aumentado; sin el truco de completado de Codex)
  orchestrator.py             (Algoritmo 1: lógica pura + run_loop, reusa F2/F3)
  llm.py                      (+ ScriptedLLM: doble multi-turno)
  gate_f4.py
  tests/
    test_prompts.py · test_orchestrator.py
    fixtures/loop/            (rounds.jsonl, loop_result.json, final_suite.java congelados)
docker/entrypoint.sh          (+ comando gate-f4)
```

### 11.8 Logging de llamadas al LLM (prompt, respuesta, tiempo) y el script de corrida real

Añadido tras cerrar §11.7 (conectividad ya cableada — ver `docs/DECISION_MODELO_LLM.md`): un wrapper transparente `LoggingLLM` en `llm.py` envuelve cualquier `LLM` y registra cada llamada (`system`, `prompt`, `response`, `elapsed_seconds`, `error`) a `out_dir/llm_calls.jsonl`, sin que `orchestrator.py` sepa que está pasando. Esto cubre automáticamente los **3** sitios donde el bucle llama al modelo — prompt inicial, prompt aumentado, y los reintentos de compile-repair (D4.4), este último **no se persistía en ningún archivo hasta ahora**. `gate_f4.py` también envuelve su `ScriptedLLM` con esto, así la evidencia queda con el mismo formato en la compuerta y en la corrida real.

**`run_experiment.py` (comando `run-f4-real`)** es el punto de entrada para la corrida científica real, deliberadamente **distinto** de `gate_f4.py`: usa `make_llm()` (el proveedor configurado por entorno, típicamente `local`/Ollama) en vez de `ScriptedLLM`, y **no afirma una tabla fija de pass/fail** — un modelo real no tiene una trayectoria cerrada como la del doble guionizado (aunque el orden de selección de mutantes sí es determinista, si el modelo mata o no cada uno no lo es). Reporta resultados (`rounds.jsonl`, `loop_result.json`, `llm_calls.jsonl`, `meta.json` con proveedor/modelo) y compara el MS final contra el techo razonado de §3 (24/27 para `isNumber`), sin exigirlo.

### 11.7 Lo que sigue: la corrida con LLM real (D4.1)

La maquinaria está probada y el conjunto-señal congelado. **Este es el momento de definir el modelo** para la corrida de verificación real.

**Modelo elegido:** `qwen2.5-coder:14b` (primario), con `qwen2.5-coder:7b` como fallback por velocidad — la justificación completa (criterios C1-C6, descarte de candidatos, y por qué un especialista de código actual de tamaño medio frente a un generalista o al 32B) está en el registro de decisión [docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md). Todos los candidatos eran modelos locales (Ollama), lo que confirma el camino de endpoint local.

Falta por concretar al cablear: el endpoint de Ollama (host vs. servicio en el compose) y añadir el adaptador `provider=local` en `llm.py::make_llm` (hoy `_DeferredAdapter` lanza `NotImplementedError`). La única variable que cambiará frente a esta corrida guionizada es la calidad de los tests generados.

---

*F4 planificada el 2026-07-24 sobre el conjunto-señal congelado real de F2, con los 7 supervivientes clasificados uno a uno. El techo de MS (24/27) y la trayectoria de rondas fueron predicciones cerradas. Implementada y verificada el mismo día: `GATE-F4 PASS (10/10)`, trayectoria coincidente ronda a ronda con la predicción, host intacto. Falta la corrida con LLM real (§11.7).*
