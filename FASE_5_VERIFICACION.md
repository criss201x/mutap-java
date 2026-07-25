# Fase 5 — Verificación: segundo sujeto + informe de evidencia: plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §8-§9 (fila F5 del §12), continuación de [FASE_4_BUCLE.md](FASE_4_BUCLE.md). F5 es la fase **culminante**: correr el experimento real con el LLM sobre 1-2 sujetos y **redactar el informe de evidencia** que confirma (o explica desviaciones de) los tres patrones de verificación contra la fuente. Las secciones 1-8 planifican; la sección 9 narra **la ejecución real** de la parte determinista (2026-07-25); las corridas con LLM real quedan pendientes de que el usuario las ejecute.

**Compuerta de salida de F5** (del plan general): los 3 patrones confirmados sobre los sujetos, o desviaciones explicadas contra la fuente, en un informe de evidencia citable. **Estado: ambos sujetos tienen ≥3 corridas reales con el 14B (práctica de las fuentes), determinismo perfecto confirmado en ambos; un bug real de extracción de valores (JUnit trunca su propio mensaje + regex perezoso) se encontró, se corrigió y se reverificó contra el modelo real** — ver §9. Falta redactar `docs/INFORME_EVIDENCIA.md`.

---

## 1. Objetivo y alcance

**Qué produce F5:** la evidencia científica final. Dos entregables:
1. **Amplitud** — correr el experimento real (LLM `qwen2.5-coder:14b`) sobre un **segundo sujeto de un proyecto Maven distinto**, para mostrar que el arnés no está sobreajustado a Zappos y que el mecanismo generaliza.
2. **El informe de evidencia** — el documento que mapea cada uno de los 3 patrones de verificación (§9 del plan maestro) a artefactos concretos de las corridas reales. **Este es el entregable que da sentido a todo el experimento** (verificación cualitativa).

**Naturaleza mixta de F5:** las corridas con LLM real las ejecuta el **usuario** (Ollama local, ≥3 repeticiones por sujeto — ver [docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md)). El trabajo de F5 es: (a) generalizar el código para el 2º sujeto y prepararlo; (b) definir el protocolo y la plantilla del informe; (c) tras las corridas, analizar los artefactos reales y completar el informe.

**Fuera del alcance:** minimización greedy (Alg. 6) → F6 opcional; cualquier tercer sujeto.

---

## 2. Decisión central (D5.1): cuál es el segundo sujeto

El plan maestro (§8) preveía `MapUtils.toString` (secundario) y `Rectangle.verticalOverlapRatio` (reserva). Con el mutador ya construido, se midió la **superficie de mutación real** de ambos (2026-07-25), lo que cambia el análisis de una intuición a un dato:

| Candidato | Mutantes compilables | Retorno | Setup del test | Rol para F5 |
|---|---|---|---|---|
| **`MapUtils.toString`** (jInstagram) | **1** (`map == null → map != null`; los otros 4 ROR son nonatos por comparación de referencia) | String | estático, solo tipos JDK → **fácil** | portabilidad + behavior repair de **String** |
| `Rectangle.verticalOverlapRatio` (tabula) | ~decenas (68 crudos: 60 ROR + 8 LCR) | float | instancia, recibe `Rectangle` (tipo del proyecto) → **caso difícil** de D4.4 | segundo **bucle completo** + repair de float |

**Recomendación: `MapUtils.toString` como sujeto 2**, honrando el diseño original ya validado. Justificación:

- **El patrón 3 (bucle) ya está fuertemente demostrado en `isNumber`** (7 supervivientes, 4 matables, trayectoria limpia 0.741→0.889). El rol del sujeto 2 **no es re-probar el bucle**, sino aportar **amplitud**: (a) portabilidad a otro proyecto Maven, (b) un **tipo de oráculo distinto** — String — que ejercita la ruta REWRITE del behavior repair con `ComparisonFailure`, un hueco que `isNumber` (booleano, solo FLIP) no cubrió.
- **Riesgo de implementación mínimo:** la ruta REWRITE para `StringLiteralExpr` **ya existe** (F3, `AssertionRepairer.literalLike`); no hace falta código nuevo del reparador. El behavior repair de String se demuestra con **casos de control** inyectados (como `gate_f3` hizo para `isNumber`), no depende del conteo de mutantes.
- **Coste de cómputo acotado:** 1 mutante → medición de MS casi instantánea, viable de repetir ≥3× en local sin horas de espera.
- **El bucle será fino y eso es honesto:** con 1 mutante, si el test-semilla lo mata hay 0 supervivientes → 0 rondas de augmentación. Se **documenta como característica del sujeto** (métodos con superficie de mutación pequeña), no como fallo. El bucle se demostró donde importa (isNumber).

**Alternativa (si se quiere un segundo bucle completo): `Rectangle.verticalOverlapRatio`.** Aportaría un bucle rico en un proyecto independiente + behavior repair de **float** + una prueba realista de la robustez de D4.4 (construcción de tipos del proyecto). Costes: (a) extender `AssertionRepairer` para literales `double/float` (~pequeño); (b) enriquecer el prompt con constructores/campos de la clase (RepoData ya los trae) para que el LLM sepa construir `Rectangle`; (c) **coste de cómputo alto** — decenas de mutantes × mvn × rondas × 3 repeticiones × LLM real ≈ horas por sujeto en local (mitigable con un tope configurable del conjunto-señal, RF2-4). Se deja como opción explícita para que el usuario decida; si la elige, se añade a este plan.

---

## 3. Generalización del código (D5.2)

`run_experiment.py`, `gate_f2/f3/f4.py` hoy fijan `SUBJECT/CLASS/METHOD` a `Zappos/Strings/isNumber`. Para F5:

- **`run_experiment.py` parametrizado por entorno:** `MUTAP_SUBJECT`, `MUTAP_CLASS`, `MUTAP_METHOD`, `MUTAP_FOCAL_FQN` (con los valores de `isNumber` como default). Así la misma imagen corre cualquier sujeto cambiando variables — coherente con la filosofía del proyecto (config por entorno).
- **Piezas que ya son genéricas** (verificado): `subject.py` deriva rutas por convención Maven para cualquier paquete; `strip_evosuite.py` quita evosuite+jupiter genéricamente (el pom de jInstagram los tiene, como Zappos); `sandbox.py`/`maven.py`/`mutation*.py`/`behavior_repair.py`/`orchestrator.py` no hardcodean sujeto.
- **Prep del sujeto 2:** verificar baseline verde de jInstagram en el contenedor (`bootstrap sachin-handiekar_jInstagram`), como se hizo con Zappos en F0. Confirmar que la entrada RepoData de `MapUtils.toString` carga (campos ya verificados: estático, JUnit 4, imports `java.util.*`).
- **Demostración del behavior repair de String:** un `gate_f3` parametrizado por sujeto (o un pequeño runner de control) que inyecte casos de control sobre `MapUtils.toString` cuyo destino se razona del código: p. ej. `assertEquals("X", MapUtils.toString(null))` (divergente, real es `""`) → **REWRITE** a `assertEquals("", ...)`; un assert que lanza (NPE con un map mal construido) → **DISCARD**; uno correcto → **KEEP**. Esto ejercita el REWRITE de String de forma determinista, sin depender del LLM.

---

## 4. Protocolo de repetición y no-determinismo (D5.3)

- **≥3 repeticiones por sujeto** con `temperature=0` (práctica de ambas fuentes; `run-f4-real` crea un directorio con timestamp por corrida, no se pisan).
- **`temperature=0` no garantiza determinismo total** en inferencia local (orden de reducción en GPU, etc.); por eso se repite y se reporta el **rango** de comportamiento, no un único número. La reproducibilidad que se persigue es de *hallazgos* (los patrones), no de *cifras* — coherente con el objetivo cualitativo.
- **Qué se agrega entre repeticiones:** para cada patrón, si se observa en la mayoría de las corridas (idealmente todas), se considera confirmado; las corridas donde el LLM produzca tests inválidos o no mate mutantes se reportan como parte del rango (y son en sí un dato sobre la capacidad del modelo, no un fallo del mecanismo).

---

## 5. Protocolo de verificación: leer los artefactos por patrón

Cómo se lee cada patrón de los artefactos que ya producen `run-f4-real` (isNumber) y el runner del sujeto 2:

| Patrón | Fuente de verdad | Cómo se confirma |
|---|---|---|
| **1 — behavior repair** | `repairs.jsonl` (del gate_f3 parametrizado, ambos sujetos) | Existe ≥1 aserción con `action=FLIP` o `REWRITE` (valor divergente corregido) y ≥1 con `action=DISCARD` (aserción que lanza, descartada); el test reconstruido **pasa contra el PUT original** (invariante de oráculo de regresión). En String (sujeto 2): al menos un REWRITE con el valor String real |
| **2 — inyección de supervivientes** | `rounds.jsonl` + `prompts/round_i.txt` + `llm_calls.jsonl` (isNumber) | En una ronda i>0, `mutant_used` estaba en `survived` de la ronda i-1, y el `mutated_method_src` de ese mutante aparece **literalmente** en el prompt persistido de esa ronda |
| **3 — fortalecimiento por rondas** | `rounds.jsonl` (isNumber) | La serie `ms` es no decreciente con ≥1 incremento estricto, y `killed(i) ⊇ killed(i-1)`. Se compara la trayectoria real del LLM contra el techo razonado (24/27) y contra la trayectoria del doble guionizado |

**Nota clave sobre el patrón 2/3 con LLM real:** el *orden de selección* de mutantes es determinista (independiente del LLM); lo que el LLM aporta es **si logra o no** escribir un test que mate al mutante inyectado. El informe reporta, por mutante superviviente, si el 14B encontró el input asesino (p. ej. `".5"`, `"+123"` para isNumber) — comparándolo con los inputs que razonamos a mano en F4 §3. Eso es exactamente "validar el modelo con el razonamiento que exige el experimento".

---

## 6. Estructura del informe de evidencia (D5.4 — el entregable)

`docs/INFORME_EVIDENCIA.md` (se redacta tras las corridas; aquí su esqueleto):

1. **Resumen:** qué se verificó, con qué modelo, sobre qué sujetos, cuántas repeticiones.
2. **Sujetos y montaje:** isNumber (Zappos) y MapUtils.toString (jInstagram); conjunto-señal congelado de cada uno; modelo/params/fecha (de `meta.json`).
3. **Patrón 1 (behavior repair):** tabla de `repairs.jsonl` de ambos sujetos; el caso FLIP (booleano, isNumber) y el caso REWRITE (String, MapUtils); el invariante de regresión. Cita la mecánica de MuTAP (Alg. 3) y la inversión deliberada de ChatTester (D3.3).
4. **Patrón 2 (inyección):** traza de una ronda real (prompt aumentado con el mutante superviviente); referencia a los `llm_calls.jsonl`.
5. **Patrón 3 (fortalecimiento):** la serie MS real del 14B por rondas frente al techo razonado; qué mutantes mató el modelo y cuáles no; comparación con la predicción de F4 §3. Discusión del rango entre repeticiones.
6. **Amplitud/portabilidad:** el arnés corrió sin cambios de código sobre un 2º proyecto Maven (solo variables de entorno).
7. **Desviaciones y límites honestos:** dónde el modelo no encontró un input asesino; el bucle fino del sujeto 2; mutantes equivalentes (MS<100% inalcanzable); el alcance v1 del behavior repair (aserciones primitivas, D3.4) y del compile-repair (D4.4). Todo contrastado contra lo que la fuente dice.
8. **Conclusión:** los 3 patrones confirmados / con las desviaciones explicadas. El mecanismo hace lo que la fuente dice que hace.

**Principio rector:** el informe reporta lo que **realmente** ocurrió, incluyendo fallos del modelo, sin adornar. La afirmación del experimento es sobre el **mecanismo**, no sobre el rendimiento del modelo; un modelo que a veces falla en escribir un test asesino sigue demostrando que el mecanismo *inyecta el mutante y refina el resultado* correctamente.

---

## 7. Compuerta de salida de F5

| # | Criterio |
|---|---|
| 1 | `run_experiment.py` parametrizado; jInstagram con baseline verde en el contenedor |
| 2 | Behavior repair de String demostrado sobre `MapUtils.toString` (control cases → `repairs.jsonl` con REWRITE de valor String; invariante de regresión) |
| 3 | ≥3 corridas reales de `run-f4-real` sobre isNumber con el 14B, artefactos completos (`rounds.jsonl`, `llm_calls.jsonl`, `meta.json`) |
| 4 | ≥1 corrida real sobre el sujeto 2 (amplitud/portabilidad) |
| 5 | Los 3 patrones confirmados en los artefactos, o cada desviación explicada contra la fuente |
| 6 | `docs/INFORME_EVIDENCIA.md` redactado a partir de los artefactos reales |
| 7 | No-regresión: gate-f1..f4 y unit siguen verdes |

---

## 8. Riesgos específicos de F5

| # | Riesgo | Mitigación |
|---|---|---|
| RF5-1 | El 14B no encuentra los inputs asesinos → patrón 3 débil en la corrida real | Se reporta honestamente por mutante; el mecanismo se demuestra igual (inyecta + refina); ≥3 repeticiones dan el rango; fallback documentado: probar el prompt aumentado con más contexto |
| RF5-2 | jInstagram no compila/baseline no verde en el contenedor | Se verifica en el prep (D5.2) antes de todo, como se hizo con Zappos en F0; `strip_evosuite` ya es genérico |
| RF5-3 | Bucle fino del sujeto 2 (1 mutante) percibido como demostración débil | Enmarcado desde el diseño: sujeto 2 = portabilidad + String repair, no re-probar el bucle (§2); el bucle está probado en isNumber |
| RF5-4 | Coste de cómputo de ≥3 corridas reales en local | isNumber (27 mutantes) es manejable; MapUtils (1 mutante) es trivial; se evita Rectangle salvo que el usuario lo pida explícitamente (§2) |
| RF5-5 | No-determinismo del LLM entre repeticiones enturbia las conclusiones | Objetivo cualitativo, no numérico; se reporta el rango; `temperature=0`; conjunto-señal congelado |

---

## 9. Orden de implementación

1. Generalizar `run_experiment.py` por entorno (`MUTAP_SUBJECT/CLASS/METHOD/FOCAL_FQN`); default isNumber.
2. Parametrizar `gate_f3.py` por sujeto (o un runner de control) para el behavior repair de String; casos de control de `MapUtils.toString`.
3. Prep de jInstagram: baseline verde en el contenedor; confirmar carga de RepoData.
4. Correr `gate_f3`-String sobre MapUtils; congelar evidencia (repairs.jsonl del sujeto 2).
5. **[Usuario]** ≥3 corridas `run-f4-real` sobre isNumber + ≥1 sobre MapUtils con el 14B.
6. Analizar los artefactos reales; redactar `docs/INFORME_EVIDENCIA.md` contra §6.
7. Actualizar este doc con la §10 de ejecución; commit **sin coautoría**.

---

## 9. Detalles de implementación — qué se ejecutó realmente

Las secciones 1-8 son el plan; esta narra la ejecución (2026-07-25) de la parte determinista de F5 (pasos 1-4 de §9 del plan). Las corridas con LLM real (paso 5) y el informe de evidencia (paso 6) quedan pendientes de que el usuario ejecute `run-f4-real` sobre ambos sujetos.

### 9.1 Segundo sujeto confirmado y generalización

El usuario validó `MapUtils.toString` como sujeto 2. `run_experiment.py` se parametrizó por entorno (`MUTAP_SUBJECT`/`MUTAP_CLASS`/`MUTAP_METHOD`, default isNumber), y se confirmó que el resto del pipeline (`subject.py`, `sandbox.py`, `strip_evosuite.py`, `maven.py`, `mutation*.py`, `orchestrator.py`) ya era genérico — sin cambios. `bootstrap sachin-handiekar_jInstagram` dio `BASELINE OK` al primer intento.

### 9.2 Behavior repair de String, demostrado con `gate_f5_repair.py`

Nuevo script (no una rama dentro de `gate_f3.py`, que queda intacto por ser evidencia congelada de F3) con un caso de control razonado del código de `MapUtils.toString`:

| Aserción de control | Predicción | Resultado real |
|---|---|---|
| `assertEquals("{}", toString(emptyMap))` | KEEP (correcta) | ✅ KEEP |
| `assertEquals("X", toString(null))` | REWRITE (real es `""`) | ✅ REWRITE, `new_value=""` |
| `assertEquals("anything", toString(mapConNullKey))` | DISCARD (NPE en `entry.getKey().toString()`) | ✅ DISCARD |

`F5-REPAIR-GATE PASS (9/9)` al primer intento tras el fix de §9.3. Confirmó algo que el plan dejaba como incógnita empírica: el regex de extracción de `expected/actual` (F1) maneja correctamente el **caso límite de cadena vacía** (`expected:<X> but was:<>`) — no hacía falta ajuste.

### 9.3 Un bug real encontrado y corregido: imports faltantes en la clase-sonda

La primera corrida de `gate-f5-repair` dio **0/7**, no por un fallo del mecanismo sino porque `behavior_repair.repair()` renderizaba la clase-sonda con `shell.render_shell(package_name, probe_class_name)` **sin pasar `entry.test_import`** — así que `HashMap`/`Map` nunca se importaban y la sonda no compilaba (`cannot find symbol: class HashMap`). Este bug **existía desde F3**, pero nunca se manifestó con `isNumber` porque su caso de control no necesitaba ningún import más allá de la clase focal — pura suerte del sujeto, no ausencia del problema. Y lo más importante: **el mismo bug estaba latente en `orchestrator.py`**, en la llamada real que usa el bucle de F4 — así que cualquier sujeto real cuyo test necesitara un import extra habría fallado en silencio (probe sin compilar → `regenerate=True`) sin que ninguna compuerta existente lo hubiera detectado.

Corregido añadiendo `test_import: str = ""` a la firma de `behavior_repair.repair()` y pasándolo en los **3** sitios que la llaman: `orchestrator.py` (el bucle real), `gate_f3.py` (ambas renderizaciones, sonda e IUT — la del IUT tenía el mismo hueco) y `gate_f5_repair.py`. Verificado sin regresión: `gate-f3` (10/10) y `gate-f4` (10/10) siguen en verde tras el fix.

### 9.4 Un detalle honesto, documentado y no corregido

El `IUT.java` reconstruido de MapUtils deja los statements de **prefijo** de la aserción descartada (`Map<String,String> bad = ...; bad.put(null, "v");`) como código muerto — `AssertionRepairer` solo elimina statements de aserción, nunca prefijos que quedaron sin uso. Es inofensivo (esos dos statements no lanzan por sí solos, así que el invariante de oráculo de regresión se sigue cumpliendo — verificado: el IUT compila y pasa), pero es una limitación real de v1. Arreglarlo de verdad requeriría análisis de vida de variables sobre todo el método — fuera del alcance de lo que F5 pedía. Documentado en `mutap_java/tests/fixtures/repair_mapUtils/README.md`.

### 9.5 Resultado y evidencia congelada

```
BASELINE OK          -- jInstagram, primer intento
F5-REPAIR-GATE PASS (9/9)  -- tras el fix de imports
GATE-F3 PASS (10/10)       -- no-regresión
GATE-F4 PASS (10/10)       -- no-regresión (orchestrator.py tocado)
```

Host verificado intacto tras todas las corridas. Evidencia real (`repairs.jsonl`, `repair_result.json`, `IUT.java` de MapUtils) congelada en `mutap_java/tests/fixtures/repair_mapUtils/` — el análogo de String a la evidencia booleana de F3.

### 9.6 Ficheros nuevos/tocados de esta fase

```
mutap_java/
  gate_f5_repair.py            (nuevo: behavior repair de String sobre MapUtils.toString)
  run_experiment.py            (parametrizado por MUTAP_SUBJECT/CLASS/METHOD; techo razonado solo para isNumber)
  behavior_repair.py           (+ parámetro test_import en repair(), bug real corregido)
  orchestrator.py              (pasa entry.test_import a repair() -- mismo bug corregido)
  gate_f3.py                   (pasa entry.test_import en ambas renderizaciones -- consistencia)
  tests/fixtures/repair_mapUtils/   (evidencia real congelada + README)
docker/entrypoint.sh           (+ comando gate-f5-repair)
```

### 9.7 Bug real encontrado ejecutando las corridas: variables de entorno no llegaban al contenedor

El usuario ejecutó dos corridas de `run-f4-real`, la segunda con `MUTAP_SUBJECT=... MUTAP_CLASS=MapUtils MUTAP_METHOD=toString` **prefijado en el shell**. Ambas corridas terminaron ejecutando `isNumber` — la segunda, sin querer, duplicada. Causa: `docker-compose.yml` solo reenvía al contenedor las variables que declara explícitamente en `environment:` (hasta ese momento, solo las `LLM_*`); exportar una variable en el shell que invoca `docker compose run` **no** la hace llegar al contenedor automáticamente — Compose no es una llamada a subproceso plano. El error era mío: las instrucciones que di no podían funcionar.

**Corregido:** se añadieron `MUTAP_SUBJECT`/`MUTAP_CLASS`/`MUTAP_METHOD` al bloque `environment:` de `docker-compose.yml` (mismo patrón `${VAR:-default}` que las `LLM_*`), y se documentó la forma **robusta ante `sudo`**: pasar `-e MUTAP_SUBJECT=... -e MUTAP_CLASS=... -e MUTAP_METHOD=...` directamente a `docker compose run` (argumento literal de la CLI, no substitución de shell — verificado que funciona independientemente de si se usa `sudo`). Verificado con un chequeo de `echo` sin coste antes de gastar otra corrida real.

Comandos corregidos (§con `-e`, ver README.md):
```bash
# isNumber, ≥3 repeticiones (ya se hizo 2×, ver §9.8)
docker compose -f docker/docker-compose.yml run --rm runner run-f4-real

# MapUtils.toString, ≥1 repetición -- AÚN PENDIENTE (la corrida anterior fue,
# sin saberlo, un duplicado de isNumber por el bug de arriba)
docker compose -f docker/docker-compose.yml run --rm \
  -e MUTAP_SUBJECT=sachin-handiekar_jInstagram -e MUTAP_CLASS=MapUtils -e MUTAP_METHOD=toString \
  runner run-f4-real
```

### 9.8 Análisis de las 2 corridas reales de `isNumber` (14B, `temperature=0`)

Aunque la segunda corrida terminó siendo un duplicado accidental de `isNumber`, **ambas son datos reales válidos** — de hecho, al ser dos corridas independientes con el mismo resultado exacto, confirman que `temperature=0` sí produjo determinismo en este caso.

**Resultado, idéntico en ambas corridas:**

| | |
|---|---|
| MS ronda 0 (test inicial del modelo) | 0.75 (18 killed / 24; distinto del MS=0.7407 del fixture de F2 — el modelo generó un test inicial de 10 aserciones, más rico que el fixture de 5) |
| Trayectoria | 0.75 → 0.7778 (ronda 1) → 0.8148 (ronda 2) → plano (rondas 3-5) |
| MS final | **0.8148** (22/27) — por debajo del techo razonado 0.8889 (24/27) |
| Parada | `NO_UNUSED_SURVIVORS` (agotamiento, como se predijo) |
| Supervivientes finales | `m009, m014, m019, m027, m032` |

**Cruce contra la predicción de F4 §3** (4 matables: m014, m016, m025, m027 · 3 equivalentes: m009, m019, m032):

| Mutante matable | ¿El 14B lo mató? | Cómo |
|---|---|---|
| **m016** (`charAt(0) > '-'`) | ✅ Sí, en la ronda 0 | El test inicial del modelo incluye `assertFalse(isNumber(" "))` (un espacio) — un testigo **distinto** al `"+123"` que yo había razonado a mano, pero de la **misma clase de equivalencia** (primer carácter no-dígito con ASCII < `'-'`). El modelo encontró el input asesino **sin que se le mostrara el mutante** |
| **m025** (`c <= '.'`) | ✅ Sí, en la ronda 2 | **No** por el test escrito *para* m025 — lo mató el test escrito para **m014** (ronda 2), como efecto colateral. Es exactamente el fenómeno que el paper de MuTAP describe (Fig. 3): un test nuevo a veces mata mutantes distintos al que se le mostró |
| **m014** (`charAt(0) < '-'`) | ❌ No, aun mostrándoselo explícitamente (ronda 2) | El modelo escribió `assertFalse(isNumber("-")); assertFalse(isNumber("--123")); assertFalse(isNumber("123-"))` — identificó correctamente el **área** del código (el manejo de `'-'`), pero exploró variantes de *guiones múltiples/mal colocados*, no la comparación **ordinal** de caracteres (`<` vs `!=`) que la mutación realmente cambia. Ninguna de las 3 aserciones toca un primer-carácter no-dígito distinto de `'-'` con ASCII < 45, que es lo único que expone la mutación |
| **m027** (`c >= '.'`) | ❌ No, aun mostrándoselo explícitamente (ronda 4) | El modelo escribió `assertTrue(isNumber("123.")); assertFalse(isNumber("123.45.67"))` con el comentario `// This should fail on the mutated version` — mostrando que **creía** haber apuntado al mutante, pero ambos inputs solo usan dígitos y `'.'` literal; ninguno usa una **letra** u otro carácter no-dígito dentro de la cadena, que es lo único que expone que `>=` acepta de más frente a `==` |

**Hallazgo adicional del patrón 1 (más fuerte que cualquier caso de control):** en la ronda 2, la propia aserción del modelo `assertFalse(isNumber("-"))` es **incorrecta** contra el PUT real — `isNumber("-")` es en realidad `true` (un solo guion pasa la primera verificación y el bucle vacío cae al `return true` final). El behavior repair lo detectó y la volteó a `assertTrue(...)` (`FLIP: 1, KEEP: 2` en esa ronda) — de forma orgánica, no en un caso inventado. Es la mejor evidencia posible del patrón 1: el mecanismo corrigiendo una equivocación real del LLM.

**Lectura honesta:** el 14B razona correctamente sobre **qué zona del código cambió** en ambos casos fallidos, pero no siempre realiza el paso de **comparación ordinal de caracteres** (ASCII) necesario para construir el input discriminante — consistente con lo que el usuario anticipó ("falta probarlo con el razonamiento que exige el experimento"). El mecanismo (inyección del mutante, patrón 2; fortalecimiento monótono, patrón 3) funciona exactamente como se diseñó independientemente de si el modelo acierta cada vez — el MS por debajo del techo razonado es información sobre la **capacidad del modelo**, no un fallo del **mecanismo**.

Patrón 2 confirmado también en las corridas reales: el `prompt.txt` de la ronda 2 contiene literalmente el fragmento del método mutado (`mutated_method_src` de m014) en la sección `# Instruction`.

### 9.9 Un bug real y serio, encontrado analizando la primera corrida de MapUtils, corregido y reverificado contra el LLM real

La corrida corregida de `run-f4-real` sobre `MapUtils.toString` dio `MS=1.0` en 1 sola ronda — exactamente el bucle fino predicho en §2. Pero al inspeccionar el `final_suite.java` con detalle (no solo el número final), la segunda aserción del modelo se veía sospechosa:

```java
assertEquals("{[ ]one -", MapUtils.toString(mapWithElements));
```

Ese `"{[ ]one -"` no es un valor Java plausible — parecía un valor truncado a medias. Investigado a fondo (no asumido), la causa real tiene **dos capas independientes**:

1. **JUnit trunca su propio mensaje.** `ComparisonFailure` usa un "compactador" que, cuando expected/actual comparten un prefijo/sufijo largo, muestra solo el fragmento distinto entre corchetes y **recorta el resto con `"..."`** — el mensaje real observado fue: `expected:<{[]one -> 1 , two -> 2 ...> but was:<{[ ]one -> 1 , two -> 2 ...>`. El valor completo **nunca llega** al mensaje; ningún regex puede recuperarlo de ahí.
2. **El propio regex de extracción (F1, `surefire.py`) se cortaba antes de tiempo.** Al ser `.*?` (perezoso), se detenía en el **primer** `>` que encontrara — y el formato de `MapUtils.toString` usa flechas `"->"`, que contienen un `>` literal. El regex nunca fue puesto a prueba contra un valor que contuviera su propio carácter delimitador.

**Verificación empírica de la gravedad** (no se asumió, se comprobó): se inyectó el `final_suite.java` de esa corrida contra el `MapUtils.java` **prístino** (sin mutar) en un contenedor aislado — **falló** (`ComparisonFailure`). Es decir: la suite generada **violaba el invariante central del mecanismo** (que behavior repair produzca un oráculo de regresión que pase contra el PUT original) — el `MS=1.0` reportado era válido por la mutación (el mutante sí murió), pero la aserción que sobrevivió en la suite era **fácticamente falsa** independientemente del mutante.

**Corrección aplicada** (`surefire.py::extract_expected_actual` / nueva `_clean_compacted_value`):
- El regex pasa de perezoso a **codicioso** (arregla la capa 2: ahora ancla correctamente en el *último* `>` del mensaje, no el primero).
- Se añade una función que **detecta la señal de truncamiento** de JUnit (`"..."` en el valor capturado, o corchetes `[`/`]` que no envuelven el valor completo — señal de compactación parcial) y, si la detecta, devuelve `None` en vez de un valor corrupto. `decide_action` (F3, ya existente) ya sabía qué hacer con `actual=None`: cae a **DISCARD** en vez de `REWRITE`. No hizo falta tocar la política de decisión, solo negarse a mentir sobre el valor extraído.

Es exactamente el límite que el plan de F3 (D3.4) ya había anticipado como razón para un "v2 con captura de `println`" — ahora con evidencia real y concreta de cuándo se dispara (valores String no triviales, con contexto compartido largo o que contienen su propio delimitador).

**Verificación de la corrección, en dos niveles:**
1. **Sin regresión:** las 10 suites de `unit` (149 chequeos) y las 5 compuertas (F1 10/10, F2 8/8, F3 10/10, F4 10/10, F5-repair 9/9) siguen en verde.
2. **Contra el LLM real, de nuevo:** se repitió la corrida real de `MapUtils.toString`. Mismo resultado superficial (`MS=1.0`, 1 ronda), pero ahora el registro de reparaciones muestra `{'KEEP': 2, 'DISCARD': 1}` (antes: `{'KEEP': 2, 'REWRITE': 1}` con el valor corrupto) — la aserción problemática se **descarta** en vez de repararse con un valor falso, y el mutante se sigue matando **correctamente** vía la aserción del mapa vacío (que siempre fue válida). Se verificó **empíricamente** (inyección directa contra el PUT prístino en un contenedor aislado) que la suite corregida **sí pasa** contra el original: `RESULT: PASSED against pristine PUT`.

El XML real de Surefire que expuso el bug se congeló tal cual (copia exacta, no reconstrucción) en `mutap_java/tests/fixtures/surefire/real_mapUtils_compacted_truncated.xml`, con su propio bloque de aserciones en `test_surefire.py` — protege el parser contra que este caso vuelva a romperse en silencio.

**Por qué esto importa para la validez del experimento:** ningún caso de control armado a mano (ninguno de F1-F5) tenía un valor de retorno con un delimitador embebido ni lo bastante largo/similar como para activar la compactación de JUnit — hacía falta un LLM real generando un valor de test no trivial (un mapa de 2 entradas, formateado con flechas) para exponerlo. Es la clase de hallazgo que **solo** la verificación con modelo real puede producir, y es exactamente el propósito de F5.

### 9.10 Las 3 repeticiones recomendadas por las fuentes, completadas

Con el fix ya verificado, se corrieron las repeticiones adicionales hasta llegar al mínimo de **3 por sujeto** (práctica de ambas fuentes — MuTAP y ChatTester repiten cada experimento varias veces por la aleatoriedad residual del muestreo). Total de corridas reales: 3× `isNumber`, 3× `MapUtils.toString` con el código ya corregido (más la 1ª corrida de MapUtils, anterior al fix, conservada como evidencia del hallazgo en §9.9, no contada entre las 3).

**isNumber — determinismo perfecto, 3/3 idénticas** (`temperature=0` realmente determinista en este caso):

| Corrida | MS final | Rondas | Parada |
|---|---|---|---|
| 1 (`20260725T152150Z`) | 0.8148148148148148 (22/27) | 6 | `NO_UNUSED_SURVIVORS` |
| 2 (`20260725T153213Z`) | 0.8148148148148148 (22/27) | 6 | `NO_UNUSED_SURVIVORS` |
| 3 (`20260725T163621Z`) | 0.8148148148148148 (22/27) | 6 | `NO_UNUSED_SURVIVORS` |

Mismo orden de mutantes usados, mismos kills nuevos por ronda, mismo `final_suite.java` en las 3 — el análisis detallado de §9.8 (qué mató el modelo, qué falló y por qué) aplica **sin variación** a las 3 corridas.

**MapUtils.toString — determinismo perfecto, 3/3 idénticas, con el fix ya activo:**

| Corrida | MS final | Rondas | `repairs` |
|---|---|---|---|
| 1 (`20260725T161528Z`, tras el fix) | 1.0 | 1 | `{KEEP: 2, DISCARD: 1}` |
| 2 (`20260725T164450Z`) | 1.0 | 1 | `{KEEP: 2, DISCARD: 1}` |
| 3 (`20260725T164608Z`) | 1.0 | 1 | `{KEEP: 2, DISCARD: 1}` |

No solo coincide el MS final: coincide el **detalle** de qué aserción se conserva, cuál se descarta y el contenido byte-a-byte de `final_suite.java` en las 3 — confirma que la corrección de §9.9 es estable, no un acierto de una sola corrida.

**Consecuencia para el informe:** con determinismo perfecto confirmado en ambos sujetos, el "rango entre repeticiones" que el protocolo (§4, D5.3) preveía reportar resulta ser **degenerado** (rango de un solo punto) — un hallazgo en sí mismo, no una laguna: a `temperature=0`, sobre estos dos sujetos y con este modelo, el comportamiento es reproducible al 100%. Host verificado intacto tras las 5 corridas adicionales de esta sección.

---

*F5 planificada el 2026-07-25. La elección del 2º sujeto se fundamenta en la superficie de mutación real medida con el mutador (MapUtils.toString: 1 mutante compilable; Rectangle.verticalOverlapRatio: ~decenas), no en estimación. Validado por el usuario: MapUtils.toString. Parte determinista implementada y verificada el mismo día (`F5-REPAIR-GATE PASS 9/9`, sin regresión en F3/F4), incluyendo un bug real de imports encontrado y corregido en 3 sitios. Corridas reales con LLM y el informe de evidencia, pendientes.*
