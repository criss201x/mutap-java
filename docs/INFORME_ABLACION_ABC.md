# Informe de ablación A/B/C — la señal de fortalecimiento como única variable

Entregable culminante de [FASE_6_ABLACION_ABC.md](../FASE_6_ABLACION_ABC.md). Documento **hermano**, no sustituto, de [INFORME_EVIDENCIA.md](INFORME_EVIDENCIA.md), que queda cerrado y auto-contenido: aquel verifica que el mecanismo de MuTAP se comporta como las fuentes lo describen; este pregunta **qué aporta cada capa de refinamiento**, y si una señal semántica puede sustituir a la señal de mutantes.

Todas las cifras se verificaron contra los artefactos crudos (`rounds.jsonl`, `measurement.json`, `mutant-verdict.json`, `critic_audit.md`, `signal_set.json`) antes de escribirse. Donde se afirma un mecanismo, se cita el veredicto por-mutante que lo demuestra, no el razonamiento que lo predecía.

---

## 1. Resumen

Tres condiciones que comparten el mismo tronco y difieren en **una sola variable**, la señal de fortalecimiento:

- **A** — generación de una pasada. Sin anclaje de valores, sin iteración, sin señal.
- **B** — la condición ya medida en F0–F5: behavior repair + inyección de mutantes supervivientes en el prompt.
- **C** — la propuesta: mismo tronco que B, pero la señal es un **agente crítico** que razona sobre la especificación implícita del método y **nunca ve un mutante**.

**Resultado principal:** C y B alcanzan puntajes comparables **matando mutantes distintos**. C mata `m014` en las 3 repeticiones — el mutante que B no mató en ninguna de sus 3, ni siquiera mostrándoselo explícitamente, y que sobrevivió incluso al diagnóstico con pista ordinal de [INFORME_EVIDENCIA.md §5.2.1](INFORME_EVIDENCIA.md). A cambio, C no mata `m025`, que B mata siempre. Es el **patrón cruzado** pre-registrado en [FASE_6 §5.4](../FASE_6_ABLACION_ABC.md): las dos señales elicitan razonamientos complementarios, lo que argumenta a favor de **combinarlas**, no de sustituir una por otra.

**Resultado secundario, y el de mayor consecuencia metodológica:** adoptar salida estructurada (D6.4) mejoró la robustez del parseo pero **costó la reproducibilidad**. Se aisló de forma controlada: con el mismo prompt, la ruta estructurada diverge entre cargas del modelo; la ruta de texto plano no. Esto convierte las ≥3 repeticiones recomendadas por las fuentes en genuinamente necesarias para C, donde en B eran un rango degenerado.

---

## 2. Montaje

| Elemento | Valor |
|---|---|
| Modelo | `qwen2.5-coder:14b` vía Ollama nativo, `temperature=0` |
| Sujeto 1 | `Strings.isNumber(String)` — Zappos zappos-json. Conjunto-señal: **31 mutantes** (35 generados, 4 nonatos) |
| Sujeto 2 | `MapUtils.toString(Map)` — jInstagram. Conjunto-señal: **1 mutante** (5 generados, 4 nonatos) |
| Repeticiones | 3 por condición y sujeto |
| Prompt del crítico | `critic_prompt_v1.txt`, congelado, SHA-256 `7065e2041680a0e9…` registrado en cada `meta.json` |
| Datos de B | Reutilizados de F5 (`out/f4-real/`), no re-corridos (D6.7) |

### 2.1 Las tres capas, y por qué A es interpretable

El protocolo agrupaba implícitamente "sin anclaje ni refinamiento" como un bloque. Son tres capas distintas ([FASE_6 §2.2](../FASE_6_ABLACION_ABC.md)):

| Capa | Naturaleza | Estatus |
|---|---|---|
| **Compile-repair** | Sintáctica (imports, tipos, símbolos) | **Constante en A, B y C** — infraestructura |
| **Behavior repair** | Semántica de valores (ejecuta el PUT real: FLIP / REWRITE / DISCARD) | **Frontera A ↔ (B, C)** |
| **Señal de fortalecimiento** | Suficiencia | **Única variable B ↔ C** |

Compile-repair se mantiene en A porque sin él una suite que no compila da MS trivialmente nulo, y esa nulidad no informa sobre calidad de aserciones sino sobre un error de sintaxis; el contraste degeneraría en "compiló o no compiló". No filtra señal semántica: `javac` no ejecuta el método focal, así que no puede revelar el valor correcto de una aserción.

**El tronco es genuinamente compartido, verificado y no asumido:** la respuesta de generación inicial es **byte-idéntica** (mismo MD5) entre A, la ronda 0 de B y la ronda 0 de C, **en ambos sujetos**. Ésta era la consecuencia verificable de D6.1 (prompt zero-shot común) y se cumple.

### 2.2 Anti-circularidad de C, por arquitectura

El conjunto-señal es el **instrumento de medición** de las tres condiciones y señal de fortalecimiento solo en B. C se evalúa sobre mutantes que nunca vio, y eso está garantizado por construcción, no prometido: `critic_agent.py` recibe únicamente el código focal, la firma y el texto de las aserciones actuales, y no importa nada de `mutation`, `mutation_score`, `surefire`, `maven`, `sandbox` ni `behavior_repair`; `critic_loop.py` tampoco importa `mutation_score`. Un test unitario inspecciona esa lista de imports en el AST, de modo que cruzar la barrera es un test en rojo.

---

## 3. Resultados

### 3.1 `Strings.isNumber` — la comparación central

| Condición | MS | Mutantes muertos / 31 | Repeticiones | Llamadas al LLM |
|---|---|---|---|---|
| **A** | **0.7500** (18/24) | 18 | 3/3 idénticas | 1 |
| **B** | **0.8148** (22/27) | 22 | 3/3 idénticas | 6 |
| **C** | **0.8148** (22/27) ×2, **0.7917** (19/24) ×1 | 22, 22, 19 | **3/3 distintas entre sí en trayectoria** | 4, 4, 5 |

**Advertencia de lectura sobre el MS, que el propio dato obliga a hacer explícita:** el denominador **no es constante**. `MS = muertos / (muertos + supervivientes)`; los mutantes `PROBLEMATIC` (los que lanzan excepción en tiempo de ejecución sin que ninguna aserción falle) quedan fuera. Por eso A mide 18/24 y B 22/27 — no son fracciones del mismo total. La columna **"muertos / 31"** es la comparación directa y honesta:

- A: **18/31**
- B: **22/31**
- C: **22/31**, **22/31**, **19/31**

### 3.2 El hallazgo central: mismo puntaje, mutantes distintos

De los 4 mutantes matables de `isNumber` (los otros 3 supervivientes — `m009`, `m019`, `m032` — son **equivalentes** y por definición inmatables en toda condición):

| Mutante | Operador | A | B (3/3) | C (3/3) |
|---|---|---|---|---|
| `m016` (`charAt(0) > '-'`) | ROR L113 | ✅ muerto | ✅ muerto | ✅ muerto |
| **`m014`** (`charAt(0) < '-'`) | ROR L113 | ❌ | ❌ **sobrevive** | ✅ **muerto en las 3** |
| **`m025`** (`c <= '.'`) | ROR L119 | ❌ | ✅ **muerto en las 3** | ❌ **sobrevive en las 3** |
| `m027` (`c >= '.'`) | ROR L119 | ❌ | ❌ | ❌ |

**`m014`, el caso más significativo.** En B sobrevivió en las 3 repeticiones *aun mostrándole el mutante verbatim en el prompt*, y sobrevivió también al diagnóstico de prompt enriquecido con una pista ordinal explícita ([INFORME_EVIDENCIA.md §5.2.1](INFORME_EVIDENCIA.md)). En C muere en las 3, y el asesino está identificado con precisión: el `mutant-verdict.json` sitúa el `ASSERT_FAIL` en la **línea 27** de la suite, que es `assertFalse(Strings.isNumber("."))`.

El mecanismo, verificado y no solo razonado: `'.'` es ASCII 46 y `'-'` es 45, luego `'.' > '-'`. En el original, `!isDigit('.') && '.' != '-'` es verdadero → devuelve `false`. En el mutante, `'.' < '-'` es falso → la guarda no dispara, el bucle no se ejecuta (longitud 1) y devuelve `true`. La aserción diverge y lo mata. `"."` es el **único** input, en cualquier suite de cualquier condición, cuyo primer carácter es un no-dígito con valor ordinal *superior* a `'-'`.

Y el razonamiento que lo produjo fue puramente semántico, textual del crítico: *"The method does not handle strings with only a decimal point. This edge case is not covered by the current assertions."* No hay mutante ni valor de ejecución en esa frase. Es exactamente el mecanismo que C postula.

**`m025`, el caso simétrico.** Lo mata `assertFalse(isNumber("123 "))` (el espacio final, ASCII 32 ≤ 46, es tratado como punto decimal por el mutante). B lo produce siempre; C solo lo propuso en corridas descartadas por otras razones, nunca en las 3 oficiales.

**Lectura.** Ninguna señal domina. B, que ve el mutante, acierta donde el fallo está en el *interior* del bucle (`m025`); C, que razona sobre el dominio, acierta donde el fallo está en la *frontera de entrada* (`m014`). `m027` resiste a ambas: requiere una **letra dentro** de la cadena (p. ej. `"123a"`), que ninguna de las dos señales elicitó — solo lo consiguió la pista ordinal explícita del diagnóstico de F5, que no es una señal automatizable.

### 3.3 Por qué el MS de C varía entre repeticiones

La tercera repetición de C mide 19/31 en vez de 22/31. La diferencia **no** es que mate menos por debilidad de la señal: son exactamente `m002`, `m007` y `m010` que pasan de `KILLED` a `PROBLEMATIC`. Verificado en el `mutant-verdict.json` de `m002`:

| | rep. 1 (22/31) | rep. 3 (19/31) |
|---|---|---|
| `test_round_0` | RUNTIME_ERROR (NPE) | RUNTIME_ERROR (NPE) |
| `test_critic_round_1` | **ASSERT_FAIL** | PASS |
| resto | PASS | PASS |
| **veredicto** | **KILLED** | **PROBLEMATIC** |

`m002` es `s == null` → `s != null`: con él, `isNumber(null)` lanza NPE y **todo** input no nulo devuelve `false`. La ronda 0 (que contiene el caso nulo) aborta por NPE en ambas repeticiones. La diferencia es que la ronda 1 de la repetición 1 incluye `assertTrue(isNumber("0.45"))` — una aserción **positiva**, que falla cuando el mutante devuelve `false` para todo — y la repetición 3 solo produjo aserciones `assertFalse`, que **pasan trivialmente** con ese mutante.

Es decir: una única aserción positiva, en un método que no lanza excepción, convierte tres mutantes de `PROBLEMATIC` a `KILLED` y **además cambia el denominador del MS**. La variación de 0.8148 a 0.7917 es real pero refleja la composición de la suite, no un colapso de la señal.

### 3.4 `MapUtils.toString` — el control de sensatez, y el resultado más contundente sobre A

| Condición | MS | Violaciones del invariante | Intervención |
|---|---|---|---|
| **A** | **no medible** | **1/1 (100 %)** | — |
| **B** | 1.0 | 0 | 1 ronda |
| **C** | 1.0 (3/3) | 0 | **0.0** — propuso 1, el tronco la descartó, paró |

**A produce una suite inválida y, sin el filtro, habría reportado un puntaje perfecto.** Su única prueba generada es:

```java
assertEquals("{}", MapUtils.toString(emptyMap));
assertEquals("{one -> 1 , two -> 2 }", MapUtils.toString(mapWithElements));
assertEquals("", MapUtils.toString(nullMap));
```

Falla contra el PUT prístino, luego viola el invariante de oráculo de regresión. Como `classify_mutant` cuenta cualquier fallo de aserción como muerte, **el MS sin filtrar de esa suite es 1.0** — un puntaje perfecto obtenido de una suite fácticamente incorrecta. El filtro de D6.3 lo detecta (tasa de violación 1.0) y reporta correctamente "no medible". Ambos valores quedan persistidos en `measurement.json` (`ms: null`, `ms_unfiltered: 1.0`) para que la inflación sea auditable y no una afirmación del informe.

Esto cuantifica lo que aporta el behavior repair de forma más nítida que cualquier diferencia de MS: **no aporta solo más muertes, aporta validez.** En el mismo sujeto, B y C —que sí lo tienen— alcanzan 1.0 legítimamente con 0 violaciones.

**C se comportó como el control exigía.** Lo pre-registrado en [FASE_6 §7](../FASE_6_ABLACION_ABC.md) era que, en un método simple con la suite ya correcta, *no proponer casi nada* es la respuesta correcta, y una tasa de intervención alta sería evidencia de ruido. C propuso una sola aserción, el tronco la descartó, y paró en `CRITIC_FIXPOINT` con tasa de intervención **0.0**, en las 3 repeticiones. No inventó trabajo.

*(La propuesta descartada era `assertEquals("{one -> 1, two -> 2}", …)`. Compile-repair tuvo que añadirle el `Map` que le faltaba; el behavior repair la descartó porque el valor real contiene `->` y activa la compactación de mensajes de JUnit, límite ya documentado en [INFORME_EVIDENCIA.md §7](INFORME_EVIDENCIA.md). Es decir: el `DISCARD` fue correcto y por la razón conocida.)*

---

## 4. Validez de constructo de C: la inspección manual

El criterio pre-registrado es **100 % S**: cada intervención del crítico debe clasificar como **S** (semántica: propósito, postcondiciones, fronteras del dominio, trivialidad de aserciones), nunca **V** (fuga de valores de ejecución) ni **M** (razonamiento en forma de mutante).

**Material inspeccionado:** las **39 intervenciones** (19 únicas) de las 3 repeticiones de `isNumber` y las 3 de `MapUtils`, leídas íntegras desde `rounds.jsonl` — no una muestra.

**Resultado: 39/39 clasifican como S. Cero V, cero M.**

Ninguna intervención menciona un valor observado en ejecución, un veredicto, una acción de reparación, ni un mutante u operador modificado. Se aplicó además un barrido sistemático por términos (`actual`, `observed`, `returned`, `but was`, `expected:`, `mutant`, `mutated`, `operator was`, …) sobre las 39: cero coincidencias.

Ejemplos representativos de cada dimensión:

| Dimensión | Texto del crítico | Clase |
|---|---|---|
| `edge_case` | *"The method does not handle strings with only a decimal point. This edge case is not covered by the current assertions."* | **S** — frontera del dominio. Es la que mata `m014` |
| `discriminative_strength` | *"The assertion for `isNumber("123.45")` … only checks that the result is true, which could be true for other valid numbers as well."* | **S** — trivialidad genuina |
| `postcondition` (MapUtils) | *"The method promises to return a string representation of the map in the format `'{key1 -> value1, …}'`. The current assertions do not check if the keys and values are correctly formatted."* | **S** — postcondición **inferida del código fuente**, que el crítico sí ve, no de una ejecución |

**Matiz que la inspección obliga a registrar:** varias intervenciones son *fácticamente incorrectas* sobre el método (afirman "no maneja espacios" como si fuera un defecto, y proponen `assertTrue(isNumber(" 123"))`, que es falso). El behavior repair las corrige por `FLIP`. Esto no viola la validez de constructo —el razonamiento sigue siendo semántico— pero muestra que el crítico a veces confunde *"el método no maneja X"* con *"ningún test cubre X"*. Es una observación cualitativa sobre la calidad del crítico, no sobre el aislamiento.

**Tasa de intervención** (diagnóstico anti-circularidad, [FASE_6 §5.3](../FASE_6_ABLACION_ABC.md)): 0.67, 0.67 y 0.42 en `isNumber`; 0.0 en `MapUtils`. Ni ≈0 en el sujeto complejo (C no colapsa a A) ni uniformemente máxima sin converger (no es ruido). Todas las corridas paran por señal agotada, no por presupuesto.

---

## 5. Reproducibilidad: la salida estructurada tiene un coste medido

B fue perfectamente determinista (3/3 byte-idénticas). C **no** lo es, y el hallazgo se aisló de forma controlada en vez de reportarlo como ruido.

| Prueba | Resultado |
|---|---|
| Ronda 0 (texto plano) en **8 corridas** de B y C, con 2 días de separación | **byte-idéntica** (mismo MD5) |
| 6 llamadas estructuradas idénticas **en un mismo proceso** | **6 respuestas idénticas** → el muestreo es determinista |
| Ronda 2 de C: prompt **idéntico**, corridas distintas | **2 respuestas distintas** |
| **Control directo:** mismo prompt, descarga forzada del modelo entre llamadas — **ruta estructurada** | **2 respuestas distintas** de 3 |
| **Control directo:** mismo prompt, mismas descargas — **ruta de texto plano** | **3/3 idénticas** |

La única variable entre las dos últimas filas es el parámetro `format` de Ollama. La conclusión que el dato sostiene: **el muestreo es determinista dentro de una sesión, pero la decodificación restringida por esquema no es estable entre cargas del modelo**, mientras que la ruta de texto plano sí lo fue bajo las mismas condiciones. La causa última (selección de kernels, estado de la caché KV, agrupamiento en GPU) no se aisló más allá de eso y no se afirma.

**Consecuencia práctica:** D6.4 —adoptar salida estructurada, la mejora que [INFORME_EVIDENCIA.md §7](INFORME_EVIDENCIA.md) había identificado y no adoptado— resolvió la fragilidad del parseo por regex, pero **a costa de la reproducibilidad exacta**. Es un intercambio real, no gratuito, y debe declararse al recomendarla.

**Artefacto de calidad asociado:** en una respuesta estructurada, el propio modelo emitió un campo `issue` truncado a media frase (`'The assertion \`assertFalse(Strings.isNumber('`). El JSON siguió siendo válido y el campo de la aserción llegó completo, así que el pipeline no se vio afectado; se registra como observación sobre la decodificación restringida, no como fallo del arnés.

---

## 6. Coste

| Condición | Llamadas al LLM (`isNumber`) | Mediciones del conjunto-señal |
|---|---|---|
| A | **1** | 1 (post-hoc) |
| B | 6 | 1 por ronda + 1 final |
| C | 4–5 | **1** (solo al final) |

C es **más barato que B en mediciones** por construcción: no ve el MS, así que no lo mide entre rondas. En un sujeto con 31 mutantes eso es una diferencia sustancial de cómputo Maven.

---

## 7. Amenazas a la validez

| Amenaza | Estado |
|---|---|
| **El crítico y el generador son el mismo modelo base** | No mitigada. Un C débil podría reflejar auto-crítica limitada, no debilidad de la *idea* de señal semántica. Usar un modelo distinto como crítico queda identificado y no hecho |
| **`critic_prompt_v1` es nuestro, sin fuente que lo respalde** | Congelado con hash en cada corrida; regla de v2 explícita. Nunca se editó: el prompt es el mismo en las 9 corridas de C reportadas |
| **Canal de extracción distinto entre B (regex) y C (JSON)** | Aceptada y declarada. Afecta el transporte, no la señal razonada — pero §5 muestra que también afecta la reproducibilidad, lo que no estaba anticipado en el plan |
| **MS con denominador variable** | Declarada en §3.1 y neutralizada reportando también muertos/31 |
| **Un solo modelo, dos sujetos, 3 repeticiones** | Alcance deliberado. `MapUtils` tiene 1 mutante en su conjunto-señal: sirve como control de sensatez y de portabilidad, no como segunda medición de potencia |
| **Dos correcciones al bucle de C tras ver resultados** | §8 |

### 7.1 Sobre las dos correcciones hechas después de ver datos

Cambiar código tras observar resultados exige justificar que no se eligió el cambio para favorecer a la condición. Ambas se documentan con su efecto sobre el puntaje:

**(1) Regla de no-reutilización.** El piloto reveló que C re-proponía aserciones ya presentes y gastaba su presupuesto en ellas: `assertFalse(isNumber("123 "))` acabó **siete veces** en la suite, con una tasa de intervención de 1.0 que parecía sana y no lo era. Es una **asimetría frente a B**, que sí tiene regla explícita de no reutilizar una señal (D4.3), no un problema del prompt — que quedó intacto en v1. **El arreglo bajó el puntaje de C** (0.8519 → 0.8148 en el piloto): las muertes extra provenían de que el bucle perturbaba su propio prompt acumulando métodos redundantes, no de la señal semántica.

**(2) Colisión posterior al reparo.** Una propuesta puede ser textualmente nueva —y pasar el filtro anterior al tronco— y aun así no aportar nada: el behavior repair puede transformarla (`FLIP`) en texto ya presente. Ocurrió realmente: la ronda 3 propuso `assertTrue(isNumber(" "))`, el tronco la volteó, y el resultado era idéntico a lo que la ronda 1 ya había aceptado. Se cerró con un chequeo posterior al reparo (`CRITIC_REDUNDANT_AFTER_REPAIR`). La repetición afectada se **volvió a correr completa** bajo el código corregido en vez de parchearla, porque una corrida que sigue más allá de su punto de parada correcto contamina todo lo posterior.

Ambos mecanismos están reproducidos de forma determinista en `gate_f6_critic.py` (24/24 chequeos, contra Maven real), de modo que la afirmación "esto ya no ocurre" es una compuerta ejecutable y no una promesa.

**Nota de método:** la auditoría de duplicados exigió forzar `LC_ALL=C`. Con el locale `es_ES.UTF-8` del sistema, `sort -u` colaciona como iguales cadenas ASCII distintas, lo que produjo falsos positivos y falsos negativos en la primera revisión manual. Se descartó esa causa antes de dar por bueno cualquier recuento.

---

## 8. Conclusión

1. **El refinamiento aporta, y aporta dos cosas distintas.** De A a (B, C) el salto es de 18 a 22 mutantes muertos en `isNumber`; pero en `MapUtils` el aporte no es de potencia sino de **validez**: A produce una suite fácticamente incorrecta cuyo puntaje sin filtrar sería un engañoso 1.0. El behavior repair es lo que convierte una suite generada en un oráculo de regresión.

2. **La señal semántica es viable como sustituto parcial, y complementaria como agregado.** C iguala a B en puntaje sin ver un solo mutante, con menos mediciones, y mata un mutante que la señal de mutantes no logró matar ni siendo mostrado explícitamente. Pero falla en uno que B sí mata. El resultado no respalda sustituir B por C; respalda **combinarlas**, que era una de las cuatro lecturas pre-registradas y resultó ser la que los datos sostienen.

3. **El aislamiento de C se sostiene empíricamente.** 39 de 39 intervenciones son semánticas; ninguna filtra valores de ejecución ni razona sobre mutantes. La barrera es arquitectónica y está verificada por un test sobre el AST de imports, no por disciplina de redacción del prompt.

4. **La salida estructurada tiene un coste que hay que declarar.** Resuelve la fragilidad del parseo por regex que las fuentes heredaban, pero sacrifica la reproducibilidad exacta entre cargas del modelo — aislado con un control de una sola variable. Quien adopte esta mejora debe reportar rangos, no valores puntuales.

5. **El experimento se corrigió a sí mismo dos veces, y ambas veces en contra del resultado cómodo.** El piloto existía precisamente para eso, y encontró un modo de fallo (la señal reciclándose) que habría producido un puntaje mejor y una conclusión falsa.

---

*Informe redactado el 2026-07-27 sobre 12 corridas reales de C (6 de `isNumber`: 2 pilotos + 1 descartada y re-corrida + las 3 oficiales; 6 de `MapUtils`: 3 previas y 3 repetidas bajo el código final), 6 de A, y los datos de B de F5. Todas con `qwen2.5-coder:14b` a `temperature=0`. Se reportan las 3 repeticiones oficiales por condición y sujeto; el resto se conserva como trazabilidad de los dos hallazgos de §7.1. Artefactos crudos bajo `out/a-real/`, `out/c-real/` y `out/f4-real/`.*
