# Fase 7 — Escala, partición señal/evaluación y generalización

Continuación de [FASE_6_ABLACION_ABC.md](FASE_6_ABLACION_ABC.md) y de su entregable [docs/INFORME_ABLACION_ABC.md](docs/INFORME_ABLACION_ABC.md). F6 verificó el **mecanismo** de las tres condiciones y produjo el hallazgo del patrón cruzado; F7 existe para convertir ese hallazgo en un **resultado sostenible**, que hoy no lo es: descansa en dos sujetos, uno de los cuales tiene un solo mutante y opera como control de sensatez.

**Compuertas de salida de F7:** (1) conjunto de 12–15 sujetos **congelado** con su justificación cuantitativa; (2) partición disjunta señal/evaluación **implementada y compuertada**, con las tres condiciones puntuadas solo sobre el conjunto reservado; (3) decisión ejecutada sobre segundo modelo y estrato post-corte; (4) informe de escala que confirme, matice o refute el patrón cruzado.

---

## 1. El problema que F7 resuelve, y uno que F6 no vio

### 1.1 Los dos límites declarados

El informe de F6 los declara en sus amenazas: dos sujetos, y `MapUtils` con un único mutante. Añadido a eso, el **efecto techo** se confirmó: en `isNumber`, B mata 22 de 24 matables (91.7 %). Con tan poco margen, el contraste B↔C tiene poca resolución — cualquier diferencia cae dentro de 2 mutantes.

### 1.2 El sesgo estructural que F6 no declaró, y que es más grave

Al preparar esta fase se verificó una asimetría que el informe de F6 no registra: **B se puntúa sobre los mismos mutantes que se le muestran.** Comprobado en los datos crudos de F5: las 5 semillas de B (`m009, m014, m019, m027, m032`) son un subconjunto de los 31 mutantes medidos.

Esto significa que B optimiza directamente contra su propio instrumento de medición, mientras que C se puntúa sobre mutantes que nunca vio. La comparación de F6 **favorece a B por construcción**. Que aun así C igualara a B refuerza el hallazgo, pero el diseño debe corregirse antes de escalar: es exactamente el "doble rol" del conjunto de mutantes que el protocolo pide resolver con una partición disjunta.

> **Consecuencia esperada y declarada por adelantado:** al puntuar B sobre un conjunto reservado, **su puntaje probablemente bajará**. Ese descenso no es un fallo de B, es la retirada de una ventaja indebida, y debe interpretarse así en el informe.

---

## 2. Hechos verificados del entorno (2026-07-27)

Medidos, no supuestos:

| Hecho | Valor | Consecuencia |
|---|---|---|
| **Superficie de mutación disponible** | Sondeo con el mutador propio sobre los 3 proyectos locales: **86 métodos focales únicos** con ≥1 mutante; **23 con ≥15 mutantes crudos** (14 estáticos, 9 de instancia) | **El conjunto de 12–15 sujetos existe sin salir de lo que ya tenemos.** Artefacto en `out/f7_surface_survey.json` — **no versionado a propósito**: incluye campos derivados de `RepoData` de ChatTester (sin licencia), así que cae bajo la separación estricta de [FASE_0 §4](FASE_0_ENTORNO.md). Es regenerable con la herramienta de §6; las cifras agregadas de esta tabla son el registro permanente |
| Operadores del mutador | ROR, LCR, COD, INC (sin aritméticos) | La superficie depende de operadores relacionales/lógicos; métodos aritméticos puros rendirán pocos mutantes |
| `tabula-java` (sujeto de reserva, nunca usado) | Java 1.8, `src/test` vacío, evosuite presente pero manejable por `strip_evosuite.py` | **Viable**, pero requiere `bootstrap` y trae dependencias pesadas (pdfbox, jts) |
| Defects4J en `/home/cristian/defects4j` | Presente pero **NO inicializado** (`project_repos/` solo tiene `get_repos.sh`, 8 KB). 17 proyectos, cientos de bugs | Usarlo exige clonar los repos (~GB) **y** adaptar el ejecutor: Defects4J opera con `defects4j compile/test`, no con Maven de dos fases |
| Modelos locales | `qwen2.5-coder:14b` (actual), **`deepseek-coder-v2:16b` disponible**, además de `qwen2.5-coder:32b`, `deepseek-coder:6.7b` y otros | El segundo modelo no tiene coste de adquisición |
| **Coste real por corrida** (isNumber, 31 mutantes) | **A ≈ 3.0 min · B ≈ 8.1 min · C ≈ 4.9 min** (media de las corridas de F5/F6) | Base para la estimación de §7 |

---

## 3. Pregunta 1 — Selección y congelamiento de sujetos

### 3.1 D7.1 — El conjunto sale de los 3 proyectos ya integrados, **no** de Defects4J

**Recomendación: no integrar Defects4J en F7.** Razones, en orden de peso:

1. **La necesidad ya está cubierta.** El sondeo arroja 23 candidatos con ≥15 mutantes crudos; se necesitan 12–15.
2. **El coste de integración no compra nada del experimento.** Defects4J aporta *fallos reales*, y este experimento no usa fallos reales: usa mutantes sintéticos. Su activo principal es irrelevante aquí. Lo que sí traería es un ejecutor distinto (`defects4j compile/test` frente a nuestro Maven de dos fases, verificado en 5 compuertas), es decir, riesgo de infraestructura ajeno a la variable en estudio.
3. **Contra la intuición, empeoraría la fuga de datos, no la mejoraría.** Defects4J es un *benchmark* masivamente estudiado y replicado en artículos; sus métodos y tests están mucho más presentes en cualquier preentrenamiento que `Zappos_zappos-json` o `jInstagram`.

**Pregunta que decide lo contrario:** si el protocolo exige comparabilidad con literatura previa que use Defects4J, ese requisito pesa más que los tres puntos anteriores y la recomendación se invierte. Es una decisión de encuadre de la tesis, no técnica — por eso se plantea explícitamente en vez de resolverse aquí. Si se invierte, F7 debe presupuestar una sub-fase de integración del ejecutor (estimada en §7.4).

### 3.2 D7.2 — Cribado en dos etapas: la superficie no es el criterio, el **margen** lo es

`isNumber` tiene 35 mutantes crudos y **aun así** B satura. La lección es que la superficie de mutación no predice el margen: lo que importa es cuántos mutantes quedan *matables pero no triviales*. Por eso el cribado es en dos etapas:

- **Etapa 1 — superficie (hecha, gratis).** Mutador sobre los 86 métodos; retener ≥15 mutantes crudos → 23 candidatos. Umbral bajable a ≥10 si hace falta equilibrio entre proyectos (jInstagram solo aporta 1 candidato a ≥15).
- **Etapa 2 — margen bajo la línea base (barata, 1 llamada al LLM por candidato).** Correr **condición A** sobre cada candidato y medir su MS. A es el piso: si A ya mata casi todo, no hay resolución para B ni C.

**Criterio de admisión pre-registrado:** se retiene el candidato si `MS(A)` cae en la franja **[0.30, 0.75]**. Por debajo de 0.30 el sujeto es probablemente inestable o dominado por mutantes problemáticos; por encima de 0.75 no queda margen (`isNumber`, con `MS(A)=0.75`, queda justo en el borde superior — se conserva por continuidad con F5/F6, marcado como sujeto de enlace).

- **Etapa 3 — congelamiento estratificado.** De los que pasen, elegir 12–15 equilibrando: proyecto (evitar que tabula domine), franja de dificultad (`MS(A)` baja / media / alta), y tamaño de superficie.

El resultado se congela en `subjects_f7.json` (identificado por `(proyecto, clase, método, statement)`, nunca por índice) y **no se modifica** después de la primera corrida definitiva. Cualquier cambio posterior es una v2 explícita del conjunto, con su motivo.

### 3.3 D7.3 — Métodos estáticos primero; los de instancia son extensión opcional

De los 23 candidatos, **14 son estáticos y 9 de instancia**. Los de instancia exigen que el modelo construya el receptor (`Rectangle`, `TextChunk`, `CohenSutherlandClipping`), algo que el prompt actual no facilita: solo muestra el método focal. Ya se anticipó en F5 (D5.1: *"enriquecer prompt con constructores"*).

**Recomendación:** construir el conjunto de F7 con los **14 estáticos** (suficientes para 12–14 sujetos) y **no tocar el prompt del tronco**, que es variable de control compartida por A, B y C.

Extender el prompt para métodos de instancia es viable y limpio —bastaría añadir constructores y campos de la clase en `_context()` de `prompts.py`, aplicado por igual a las tres condiciones— pero es un cambio del tronco a mitad de experimento. Queda como **extensión identificada y no adoptada**, en el mismo registro que la salida estructurada en F5. Si se adopta, exige rehacer las corridas de los sujetos afectados, no mezclarlas.

---

## 4. Pregunta 2 — La partición señal / evaluación (el núcleo de F7)

### 4.1 D7.4 — Partición disjunta y estratificada

Para cada método focal, tras generar los mutantes y filtrar los nonatos:

1. Particionar el conjunto en **`M_señal`** y **`M_eval`**, aproximadamente 50/50.
2. **Estratificar** por (a) **operador** (ROR / LCR / COD / INC) y (b) **línea del código focal**, de modo que ambas mitades tengan composición comparable y cubran las mismas regiones. Sin estratificar, el azar puede dejar todos los mutantes de una rama en un lado y sesgar la medición.
3. Asignación con **RNG sembrado**; la semilla se registra en cada `meta.json`, de modo que la partición es reproducible y auditable.
4. `M_eval` se persiste y **nunca** se pasa al bucle de ninguna condición.

### 4.2 D7.5 — Quién ve qué

| | Fuente de la señal | Instrumento de medición |
|---|---|---|
| **A** | — | `M_eval` |
| **B** | **solo `M_señal`** | `M_eval` |
| **C** | crítico semántico (ningún mutante) | `M_eval` |

Esto elimina el doble rol de §1.2: ninguna condición se puntúa sobre lo que se le mostró. B sigue midiendo sobre `M_señal` **dentro** del bucle —lo necesita para saber qué mutante sigue vivo y elegir la siguiente semilla—, pero esa medición interna ya no es la que produce el número reportado.

**Efecto colateral favorable en coste:** al medir el puntaje final sobre la mitad reservada, y las rondas de B sobre la otra mitad, el gasto de Maven por corrida **baja**, no sube. La partición es neutra-a-positiva en cómputo.

### 4.3 D7.6 — La forma fuerte: PIT como instrumento de evaluación independiente

La partición resuelve el solapamiento de *identidad* (mismo mutante como señal y como medida), pero ambas mitades siguen viniendo del **mismo motor**, así que comparten sus sesgos y sus puntos ciegos.

La forma fuerte de resolver el doble rol es usar **dos motores**: nuestro mutador para la señal, **PIT para la evaluación**. Y hay un argumento técnico preciso para que esto sí funcione ahora, aunque el plan original descartara PIT:

> [PLAN_MIGRACION §7](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) rechazó PIT para el rol de **señal** porque el bucle necesita *materializar* cada mutante y ejecutarlo bajo nuestro criterio de tres vías, y PIT no expone el fuente mutado. Pero el rol de **evaluación** no requiere materializar nada: solo necesita el agregado killed/survived de una suite dada, que es exactamente lo que PIT reporta de forma nativa.

Es decir, la objeción que descartó PIT **no aplica al rol nuevo**. El propio plan ya contemplaba PIT como cross-check opcional; F7 lo convierte en el instrumento primario si el spike sale bien.

**Plan escalonado, para no arriesgar la fase entera en una integración:**
- **Nivel 1 (garantizado):** partición D7.4/D7.5 con nuestro motor. Se implementa siempre.
- **Nivel 2 (spike acotado):** verificar que PIT 1.x corre sobre los proyectos en JDK 8 y produce killed/survived para una suite inyectada. Si funciona, se reporta **ambas** mediciones (nuestro `M_eval` y PIT) y su concordancia se vuelve un resultado en sí mismo. Si no, se documenta el intento y se queda el Nivel 1.

El spike tiene un plazo fijo: **si no está verde en una jornada de trabajo, se abandona** y F7 continúa con el Nivel 1. Sin esa regla, una integración de herramienta se come la fase.

### 4.4 Los mutantes equivalentes, ahora que hay 15 sujetos

En `isNumber` fueron 3 de 27, identificados por razonamiento manual. A escala eso no es viable. La partición además puede repartirlos de forma desigual y mover el techo de un sujeto sin que se note.

**Tratamiento:** no se intenta detectarlos *a priori* (es indecidible). Se reporta, por sujeto, el conjunto de mutantes que **sobreviven a las tres condiciones en todas las repeticiones y con ambos modelos** como *candidatos a equivalentes*, y se declara el techo empírico resultante. Es una medida, no una afirmación de equivalencia.

---

## 5. Pregunta 3 — Segundo modelo y estrato post-corte

### 5.1 D7.7 — `deepseek-coder-v2:16b` sobre un subconjunto, no sobre la rejilla completa

**Recomendación: sí, pero acotado.** El hallazgo titular de F6 —C mata `m014`, que B no mató ni mostrándoselo— es exactamente el tipo de resultado que puede ser un artefacto de un modelo. Replicarlo (o no) en una familia distinta es de alto valor.

Rejilla completa con dos modelos duplica el coste. Propuesta: **5 de los 12–15 sujetos**, elegidos para cubrir las tres franjas de dificultad, con las 3 condiciones y 3 repeticiones. Suficiente para responder *"¿el patrón cruzado se sostiene con otro modelo?"* sin duplicar la fase.

Nota de diseño: el crítico de C usa **salida estructurada**, y `deepseek-coder-v2` debe soportar el parámetro `format` de Ollama. **Verificar con una llamada de humo antes de presupuestar nada** — es el mismo tipo de comprobación barata que evitó sorpresas en F6.

### 5.2 D7.8 — El estrato post-corte es una **sonda**, no un control, y hay que decir por qué

Los sujetos actuales (Zappos 2015, jInstagram, tabula) son repos públicos antiguos: están casi con certeza en el preentrenamiento. Defects4J, más aún.

Ahora, el argumento que ordena la prioridad de este punto:

> La fuga de datos afecta a **A, B y C por igual** — comparten generador, prompt inicial y sujetos. Por tanto **el contraste B↔C, que es la hipótesis del estudio, es robusto a la fuga.** Lo que la fuga amenaza son los *niveles absolutos* de MS y la generalización a código no visto, es decir, la **validez externa**, no la interna.

Esto no lo vuelve irrelevante, lo vuelve **secundario frente a D7.4**. Recomendación: incluir un estrato pequeño de **2–3 sujetos post-corte** como sonda de fuga, no como brazo completo. Vías, de menor a mayor coste:

1. Métodos añadidos **después de 2024** en proyectos Java activos (commits recientes), con licencia permisiva.
2. Métodos escritos por el investigador con la misma forma que los sujetos reales (mayor control, menor validez externa: dejan de ser código encontrado).

Y una declaración de honestidad que debe ir en el informe: **no podemos verificar los datos de entrenamiento de un modelo.** "Post-corte" es una inferencia por fecha, no una garantía. Se reporta como sonda con esa limitación explícita.

---

## 6. Lo que hay que construir

| Pieza | Qué hace | Riesgo |
|---|---|---|
| `subject_survey.py` | El sondeo de superficie, versionado (hoy fue un script ad-hoc; su salida está en `out/f7_surface_survey.json`) | Bajo |
| `subject_set.py` + `subjects_f7.json` | Cribado por etapas, estratificación y **congelamiento** del conjunto | Bajo |
| `partition.py` | Partición estratificada sembrada `M_señal` / `M_eval`; se persiste en el `signal_set.json` de cada corrida | **Medio** — es el corazón metodológico de F7; necesita pruebas unitarias propias (estratos balanceados, disjunción, reproducibilidad por semilla) |
| Cambios en `run_experiment.py` / `run_a.py` / `run_c.py` | B siembra solo de `M_señal`; las tres puntúan solo sobre `M_eval` | Medio — toca el bucle verificado de B; exige que `gate-f4` siga verde |
| `gate_f7_partition.py` | Compuerta: disjunción, balance de estratos, reproducibilidad, y que **ninguna condición vea `M_eval`** | Bajo |
| Bootstrap de `tabula-java` | Warm-up de dependencias + baseline verde | **Medio** — pdfbox/jts son pesadas; puede haber sorpresas de resolución como el evosuite de F0 |
| Spike de PIT (D7.6) | Evaluación con motor independiente | **Alto, acotado por plazo** |

**Regla que se mantiene de F6:** el aislamiento de C es arquitectónico y está verificado por un test sobre el AST de imports. `partition.py` **no** debe ser importable desde `critic_agent.py` ni desde `critic_loop.py`; el tripwire existente debe extenderse para incluirlo.

---

## 7. Coste y plan de ejecución

### 7.1 Estimación, anclada a medición real

Base medida en `isNumber` (31 mutantes): A ≈ 3.0 min, B ≈ 8.1 min, C ≈ 4.9 min → **16 min por sujeto y repetición** para las tres condiciones.

| Bloque | Cálculo | Estimado |
|---|---|---|
| Cribado etapa 2 (A sobre 23 candidatos) | 23 × 3 min × ~1.2 | **~1.5 h** |
| Rejilla principal (14 sujetos × 3 condiciones × 3 reps) | 14 × 3 × 16 min × ~1.2 | **~13.5 h** |
| Generalización (5 sujetos × 3 × 3, deepseek) | 5 × 3 × 16 min × ~1.2 | **~5 h** |
| Estrato post-corte (3 sujetos × 3 × 3) | 3 × 3 × 16 min | **~2.5 h** |
| **Total de cómputo** | | **~22 h** |

El factor ~1.2 corrige que varios candidatos tienen más superficie que `isNumber`; la partición 50/50 empuja en sentido contrario (menos mutantes que medir), así que la estimación es conservadora. Es carga desatendida, ejecutable en lotes nocturnos.

### 7.2 Orden de ejecución

1. **Bootstrap de tabula** y confirmación de baseline verde. *(Bloqueante: 12 de 23 candidatos son suyos.)*
2. **Implementar y compuertar la partición** (D7.4/D7.5) con las compuertas existentes en verde. Sin corridas reales todavía.
3. **Cribado etapa 2** y **congelamiento** de `subjects_f7.json`.
4. **Spike de PIT**, con plazo de una jornada. Sigue el camino que salga.
5. **Rejilla principal** en lotes.
6. **Generalización** (deepseek) y **estrato post-corte**.
7. **Informe de escala** — `docs/INFORME_ESCALA_F7.md`, hermano de los dos anteriores.

### 7.3 Lecturas pre-registradas del resultado

Se fijan **antes** de correr, como en F6 §5.4:

| Resultado sobre 12–15 sujetos | Lectura |
|---|---|
| El patrón cruzado se repite (C mata mutantes que B no, y viceversa) en varios sujetos | Resultado fuerte: las señales son complementarias, y F6 no fue casualidad |
| C domina a B de forma consistente | La señal semántica sustituye a la de mutantes — resultado más fuerte que el de F6 |
| B domina a C una vez retirada su ventaja indebida | La señal de mutantes es superior; C queda como complemento barato |
| Sin diferencia sistemática, alta varianza entre sujetos | El efecto de F6 era específico del sujeto; se reporta como negativo, que es un resultado válido |

### 7.4 Si se invierte D7.1 (Defects4J entra)

Sub-fase adicional: inicializar Defects4J (clonado de repos), y **adaptar el ejecutor** — o bien envolver `defects4j compile/test` tras la interfaz de `maven.py`, o bien restringirse a los proyectos Defects4J que sean Maven nativos. Estimación: **1–2 jornadas de integración más su verificación**, antes de poder correr nada. No se recomienda salvo que la comparabilidad con literatura previa sea requisito.

---

## 8. Amenazas a la validez propias de F7

| Amenaza | Tratamiento |
|---|---|
| **La partición cambia las reglas respecto de F6** | Los números de F7 **no son comparables** con los de F6 y no deben presentarse en la misma tabla. F6 mide con el diseño que favorecía a B; F7 con el corregido. Se declara explícitamente |
| Los 3 proyectos son de un mismo nicho (parsing/JSON/PDF) | Se declara. Es una limitación de validez externa que el estrato post-corte mitiga parcialmente |
| Estratos de partición desbalanceados en métodos con pocos mutantes | Umbral mínimo: si un método rinde <10 mutantes tras el filtro de nonatos, se excluye del conjunto (partirlo dejaría mitades sin poder estadístico) |
| Sesgo compartido del motor único | Es justo lo que D7.6 (PIT) ataca. Si el spike falla, la limitación **queda declarada**, no resuelta |
| Coste empuja a recortar repeticiones | La no-reproducibilidad de la salida estructurada (F6 §5) hace que las 3 repeticiones sean **obligatorias para C**. Si hay que recortar, se recortan sujetos, nunca repeticiones |

---

## 8.1 Dos cautelas para la redacción del artículo (no son cambios al plan)

Registradas aquí para que no se pierdan entre el plan y el informe final. Ninguna altera el procedimiento; ambas son exigencias de **cómo se escribe** el resultado, y el material para cumplirlas ya está en este documento.

1. **Cerrar por escrito el encuadre de la renuncia a Defects4J.** El artículo debe declarar la decisión D7.1 con sus tres razones (necesidad ya cubierta por el sondeo; el activo de Defects4J son fallos reales que este experimento no consume; su condición de benchmark masivamente replicado lo hace *más* susceptible de memorización), y declarar también qué requisito la invertiría. Sin ese párrafo, la ausencia de Defects4J se lee como omisión en vez de como decisión razonada. Material: §3.1.
2. **Modular la conclusión al nicho de los sujetos.** Los tres proyectos son de un mismo dominio (parsing / JSON / extracción de PDF). Toda afirmación de generalidad debe ir acotada a ese nicho, y el estrato post-corte y el segundo modelo deben presentarse como lo que son —sondas de generalización parcial—, no como prueba de validez externa. Material: §5.2 y la tabla de §8.

---

## 9. Resumen de decisiones a validar

| # | Decisión | Recomendación |
|---|---|---|
| **D7.1** | Origen de los sujetos | **Los 3 proyectos ya integrados, no Defects4J.** Se invierte solo si la comparabilidad con literatura previa es requisito de la tesis |
| **D7.2** | Cribado por **margen** (`MS(A)` ∈ [0.30, 0.75]), no por superficie | Sí — `isNumber` demuestra que la superficie no predice el techo |
| **D7.3** | Solo métodos estáticos (14 disponibles); prompt del tronco intacto | Sí. Instancia = extensión identificada y no adoptada |
| **D7.4** | Partición disjunta estratificada por operador y línea, sembrada | Sí — es el núcleo de la fase |
| **D7.5** | Las tres condiciones se puntúan **solo** sobre `M_eval`; B siembra solo de `M_señal` | Sí, **aceptando que el puntaje de B probablemente baje** |
| **D7.6** | PIT como evaluador independiente, spike con plazo de una jornada | Sí, escalonado: Nivel 1 siempre, Nivel 2 si el spike sale |
| **D7.7** | `deepseek-coder-v2:16b` sobre 5 sujetos, previa prueba de humo de salida estructurada | Sí |
| **D7.8** | Estrato post-corte de 2–3 sujetos como **sonda** de fuga, con su limitación declarada | Sí, prioridad menor que D7.4 |
| **D7.9** | Informe nuevo `docs/INFORME_ESCALA_F7.md`; los de F5 y F6 quedan cerrados | Sí |

---

*F7 planificada el 2026-07-27. Los hechos de §2 se midieron directamente: el sondeo de superficie sobre 86 métodos (`out/f7_surface_survey.json`), el estado de Defects4J, los modelos locales, los tiempos de pared de las corridas de F5/F6, y el doble rol de B en los datos crudos de F5. Nada implementado aún: plan pendiente de validación.*
