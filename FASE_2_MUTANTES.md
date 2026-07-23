# Fase 2 — Conjunto-señal de mutantes + Mutation Score: plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §5 y §6.2 (fila F2 del §12), continuación de [FASE_1_ARNES.md](FASE_1_ARNES.md). Las secciones 1-9 **planifican** F2 (generador de mutantes, filtro de nonatos, medición del MS); la sección 10 narra **la ejecución real** (2026-07-22/23).

**Compuerta de salida de F2** (del plan general): mutantes de `isNumber` materializados y compilables; el criterio de 3 vías (muerto / superviviente / problemático) coincide con la verificación manual de mutantes elegidos a mano. **Estado: `GATE-F2 PASS (8/8)`, primer intento real** — ver §10.4.

---

## 1. Objetivo y alcance

**Qué construye F2:** la pieza que MuTAP tenía como MutPy y que en Java no existe llave-en-mano — un **generador de mutantes** que opera sobre el método focal — más la **medición del Mutation Score** sobre un conjunto-señal congelado. Es el juez de calidad del experimento (§3.3 del informe MuTAP: el MS, no la cobertura) y la fuente de la señal que F4 devolverá al prompt.

**Dentro del alcance:**
- Herramienta Java `FocalMethodMutator` (JavaParser): un operador a la vez sobre el método focal, cada mutante materializado como `.java` completo.
- Filtro de nonatos: descartar mutantes que no compilan (en Java la compilación es un paso real, a diferencia de Python).
- Congelado del conjunto-señal (`signal_set.json`) — mismas rondas, mismos mutantes → rondas comparables (requisito del patrón de verificación 3).
- `mutation_score.py`: por cada mutante vivo, swap sobre la clase focal → ejecutar el test → clasificar en 3 vías → MS. **Reutiliza `maven.py`/`surefire.py`/`sandbox.py` de F1 tal cual** (el pago de haber reimplementado el arnés).
- Conexión del `FixtureLLM` (F0) como test-semilla: el `isNumber.java` fixture es la suite que mata/deja-vivos a los mutantes.

**Fuera del alcance (explícito):**
- Behavior repair de las aserciones → F3.
- Prompt aumentado y bucle → F4.
- Minimización greedy → F6.
- Operadores Python-específicos de MuTAP (AOD, SIR, EHD, EXS): no aplican o son de baja utilidad en Java; se omiten en v1 (§3).

---

## 2. Decisiones de F2

### D2.1 — La herramienta Java vive en NUESTRO repo, como módulo Maven propio con fat jar

Coherente con F0 §4.2 (las tools nuevas **no** van dentro de `ChatTester/Java_Analyzer/`, que es un árbol ajeno ignorado) y con F0 §6 I1 (JDK 8 no ejecuta `java Fichero.java` → hay que compilar a `.class`). Diseño:

- `mutap_java/java_tools/` es un **módulo Maven propio** (`pom.xml` calcado del de `Java_Analyzer` como referencia: `maven.compiler` 8, encoding UTF-8) que declara `com.github.javaparser:javaparser-core:3.24.7` (artefacto estándar en Maven Central; el `Java_Analyzer` original usa el `symbol-solver-core`, pero para mutación puramente sintáctica basta el `core`).
- Se empaqueta como **fat jar** (`maven-assembly-plugin`, `jar-with-dependencies`) → `mutator.jar` autocontenido, invocable con `java -jar mutator.jar <args>`. Evita construir el classpath a mano y no acopla el runtime al volumen `m2-cache`.
- **Se compila en el build de la imagen** (`mvn -f mutap_java/java_tools/pom.xml package`), quedando en `/opt/mutap/java_tools/mutator.jar`. Es nuestro código (fine to bake); JavaParser es Apache-2.0/LGPL-3 dual — al empaquetarlo elegimos la vía Apache-2.0, ya atribuida en `NOTICE`.
- El lado Python invoca el jar por `subprocess` y consume su salida JSON — exactamente el patrón con que ChatTester invoca `PublicInfo_collection` (`java -cp … Clase args` → stdout), aquí modernizado a `java -jar` + JSON.

### D2.2 — La medición del MS reutiliza el arnés de F1 sin tocarlo

El bucle "por cada mutante: swap → compilar+ejecutar → leer veredictos" es exactamente `maven.compile_and_test` de F1 con la clase focal intercambiada. F2 **no reimplementa** ejecución ni parsing: importa `maven`, `surefire`, `sandbox`. Lo único nuevo en Python es (a) el swap del archivo focal y (b) la agregación de los veredictos por-testcase de F1 en un veredicto por-mutante. Esto valida retroactivamente la decisión D1 de F1 (arnés propio, tipado, reutilizable).

### D2.3 — Regla de agregación por-mutante (precedencia KILLED > PROBLEMATIC > SURVIVED)

MuTAP corre todas las aserciones en **una sola** función `test()`, así que la primera que falla decide (corto-circuito). Con JUnit y varios `@Test` **todos** corren y Surefire reporta cada uno, lo que obliga a una regla de agregación que el original no enfrenta. Regla adoptada, fiel a la intención de MuTAP ("muerto = el test detecta el fallo por aserción"):

```
infra_error (timeout / no report)          → PROBLEMATIC
algún testcase ASSERT_FAIL                  → KILLED        (la suite detectó el fallo vía oráculo)
si no, algún testcase RUNTIME_ERROR         → PROBLEMATIC   (la suite no pudo evaluar limpio)
si no (todos PASS)                          → SURVIVED
MS = killed / (|vivos| − problemáticos)
```

Precedencia **KILLED > PROBLEMATIC**: si algún `@Test` mata al mutante por aserción, cuenta como muerto aunque otro `@Test` reviente con excepción. Es una decisión defendible y se documenta explícitamente (no es derivable del código de MuTAP porque su diseño de una-sola-función no lo plantea).

---

## 3. La herramienta Java: `FocalMethodMutator`

**Invocación:** `java -jar mutator.jar <Focal.java> "<methodName>" <outDir>`
**Salida:** un `.java` completo por mutante en `<outDir>/mutant_<NNN>.java` (copia del original con **un** cambio) + un manifiesto JSON por stdout: lista de `{id, operator, line, original, mutated, mutated_method_src}`.

- `mutated_method_src` = el método focal mutado pretty-printeado por JavaParser. F2 no lo usa, pero F4 lo inyecta en el prompt (componente SM del Alg. 5); es barato emitirlo ahora.
- **Un operador a la vez** (fidelidad a MuTAP §4.1.5): cada mutante difiere del original en exactamente una expresión.
- **Solo se muta dentro del método focal** — es lo que define el conjunto-señal.

**Operadores v1** (subconjunto de la Tabla 1 de MuTAP aplicable a Java; entre paréntesis, sitios reales en `isNumber`, líneas 112-124):

| Operador | Mecanismo JavaParser | Sitios en `isNumber` |
|---|---|---|
| **ROR** — relational replacement | `BinaryExpr` con op ∈ {`==`,`!=`,`<`,`<=`,`>`,`>=`} → cada uno de los otros 5 | `s==null`, `length()==0`, `charAt(0)!='-'`, `i<length()`, `c=='.'`, `decimal==1` |
| **LCR** — logical connector replacement | `BinaryExpr` con op ∈ {`&&`,`||`} → el otro | `||` (l.112), `&&` (l.113) |
| **COD** — conditional operator deletion | `UnaryExpr` `LOGICAL_COMPLEMENT` (`!`) → quitar el `!` | `!Character.isDigit(...)` (l.113) |
| **UOI/AOR** — increment replacement | `UnaryExpr` `POSTFIX_INCREMENT` (`++`) → `DECREMENT` | `i++` (l.116), `decimal++` (l.121) |

Tamaño esperado bruto ≈ 6 sitios ROR × 5 + 2 LCR + 1 COD + 2 incrementos ≈ **35 mutantes**, que tras el filtro de nonatos y dedup quedan en ~20-30 vivos — dentro del techo de ≤30 que el plan (§6.2) recomienda para acotar el coste de cada medición de MS. COI (inserción de negación) y AOR sobre binarias aritméticas se dejan como extensión si el conjunto resultara pobre; en `isNumber` no hacen falta.

---

## 4. Conjunto-señal y filtro de nonatos

**Filtro de nonatos** (paso que MuTAP no necesitaba: en Python todo mutante MutPy es "ejecutable"; en Java compilar es real): tras generar, por cada mutante se hace swap sobre la clase focal en el sandbox + `mvn test-compile`; los que no compilan se descartan. (En `isNumber` casi todos compilarán — ROR/LCR entre tipos compatibles siempre; un caso posible de nonato: ninguno evidente aquí, pero el filtro es obligatorio por diseño.)

**`signal_set.json`** (congelado tras generar+filtrar; contrato que heredan F3/F4):
```json
{
  "subject": "Zappos_zappos-json",
  "focal_class": "com.zappos.json.util.Strings",
  "focal_method": "isNumber(String s)",
  "generated_at": "<UTC>",
  "mutator_version": "v1",
  "mutants": [
    {"id": "m007", "operator": "ROR", "line": 120,
     "original": "decimal == 1", "mutated": "decimal != 1",
     "mutated_method_src": "public static boolean isNumber(String s){ ... }",
     "compiles": true}
  ]
}
```
Una vez escrito, **no se regenera**: mismas rondas de F4 se miden contra el mismo conjunto → los conjuntos `killed` son comparables ronda a ronda (patrón 3). Se persiste en `out/<run>/signal_set.json` y, por ser evidencia pequeña y determinista, puede commitearse.

---

## 5. Medición del Mutation Score (`mutation_score.py`)

```
setup (una vez):
  open_subject(Zappos)                       # sandbox efímero /work (sandbox.py, F1)
  inyectar test-semilla (isNumber.java del FixtureLLM) en src/test
  ws.commit("baseline + seed test")          # el test entra en el punto de reset

por cada mutante vivo del signal_set:
  copiar mutant_<id>.java  →  src/main/java/com/zappos/json/util/Strings.java
  result = maven.compile_and_test(ws.root, "StringsMutapTest", ...)   # F1, sin cambios
  verdict = classify_mutant(result)          # regla D2.3
  ws.reset()                                  # git restore: vuelve Strings.java, el test queda (está commiteado)
MS = |killed| / (|vivos| − |problemáticos|)
```

- **Detalle de sandbox** (aprendido en F1): el test-semilla se inyecta y se **commitea** en el sandbox *antes* del bucle, de modo que `ws.reset()` (que hace `git restore .`) revierte el swap del mutante **pero conserva el test**. `sandbox.open_subject` ya hace un commit baseline al abrir; aquí se re-commitea tras inyectar el test.
- **`classify_mutant(result)`** es función pura sobre un `HarnessResult` → **unit-testeable sin Maven** con `HarnessResult` sintéticos (mismo enfoque que el timeout de F1).
- **Coste**: ~|vivos| × (mvn test acotado ~20-40 s). Con ~25 mutantes, una medición ≈ 10-15 min. Mitigaciones ya presentes en `maven.py`: `-Dtest` acotado, `-o` offline (con el fallback de F1), sin `clean` entre swaps (recompilación incremental de solo la clase intercambiada). El proveedor JUnit4 ya quedó cacheado en F1.
- **Salida** `mutation_score.json`: `{ms, killed:[ids], survived:[ids], problematic:[ids], per_mutant:{id: {verdict, failing_tests}}}`.

---

## 6. Módulos y correspondencia

| Nuevo | Rol | Referencia / reutiliza |
|---|---|---|
| `mutap_java/java_tools/pom.xml` | módulo Maven del tool | plantilla: `ChatTester/Java_Analyzer/pom.xml` |
| `mutap_java/java_tools/src/main/java/mutap/FocalMethodMutator.java` | generador de mutantes | JavaParser; concepto: MutPy como generador de variantes (informe MuTAP §6) |
| `mutap_java/mutation.py` | invoca el jar, filtra nonatos, congela `signal_set.json` | usa `sandbox`, `maven` (test-compile) de F1 |
| `mutap_java/mutation_score.py` | swap + medición 3-vías + MS | **reusa** `maven`, `surefire`, `sandbox`; `classify_mutant` nuevo |
| `mutap_java/gate_f2.py` | compuerta F2 | orquesta §7 |
| `mutap_java/tests/test_mutation_score.py` | agregación 3-vías con `HarnessResult` sintéticos | estilo F1 (host-only, sin Maven) |
| Dockerfile | + paso `mvn package` del tool; entrypoint `gate-f2` | — |

Enums nuevos en `model.py`: `MutantVerdict = KILLED | SURVIVED | PROBLEMATIC | STILLBORN`.

---

## 7. La compuerta F2

Dos capas, como en F1 (lógica pura sin Maven + integración real en contenedor):

**7a — unit test de la agregación** (`test_mutation_score.py`, host-only): alimenta `classify_mutant` con `HarnessResult` sintéticos que cubren cada rama de D2.3 (todos PASS → SURVIVED; un ASSERT_FAIL → KILLED; ASSERT_FAIL + RUNTIME_ERROR → KILLED por precedencia; solo RUNTIME_ERROR → PROBLEMATIC; `infra_error` → PROBLEMATIC) y verifica el cálculo de MS con problemáticos excluidos del denominador.

**7b — compuerta real en contenedor** (`gate-f2`): genera mutantes de `isNumber`, congela el conjunto-señal, mide MS con el test-semilla, y **verifica 3 mutantes elegidos a mano** cuyo veredicto razoné a partir del fuente (líneas 112-124) y de las 5 aserciones del fixture (`"123"`✓, `"-4.5"`✓, `"12.3.4"`✗, `""`✗, `null`✗):

| Mutante (ROR sobre `isNumber`) | Razonamiento | Veredicto esperado |
|---|---|---|
| `decimal == 1` → `decimal != 1` (l.120) | en `"-4.5"`, al primer `.` con `decimal=0`, `0!=1` es true → `return false`; el test espera `true` → falla por aserción | **KILLED** |
| `s.length() == 0` → `s.length() <= 0` (l.112) | `length()` nunca es negativo → `<=0` ≡ `==0`: **mutante equivalente**, ningún input lo distingue | **SURVIVED** |
| `i < s.length()` → `i <= s.length()` (l.116) | en `"123"` y `"-4.5"` el bucle lee un char pasado el final → `charAt(len)` lanza `StringIndexOutOfBounds`; ningún assert falla limpio, solo excepción | **PROBLEMATIC** |

Estos tres cubren las tres vías con predicción cerrada, y de paso ilustran dos matices citables del experimento: el **mutante equivalente** (por qué MS=100% puede ser inalcanzable, plan §9) y el **problemático** (por qué se excluye del denominador). Los tres son swaps ROR que el mutador genera; se localizan en el `signal_set.json` por `(operator, line, mutated)`.

**Tabla de aceptación** (todo, en contenedor):
| # | Chequeo |
|---|---|
| 1 | ≥15 mutantes generados; `signal_set.json` congelado y bien formado |
| 2 | Todos los mutantes del conjunto-señal compilan (filtro de nonatos efectivo) |
| 3 | MS calculado; `killed` no vacío **y** (`survived` ∪ `problematic`) no vacío (las 3 vías se ejercitan) |
| 4 | Los 3 mutantes hand-picked reciben exactamente KILLED / SURVIVED / PROBLEMATIC |
| 5 | Host intacto; `out/f2-gate/<ts>/` con `signal_set.json`, `mutation_score.json`, mutantes materializados, meta |
| 6 | (7a) unit test de agregación en verde, host-only |

---

## 8. Riesgos específicos de F2

| # | Riesgo | Mitigación |
|---|---|---|
| RF2-1 | JavaParser reformatea todo el archivo al re-imprimir (no solo la línea mutada) → diffs enormes, `line` del manifiesto no casa | Usar `LexicalPreservingPrinter` de JavaParser (conserva el formato original y solo cambia el nodo mutado); el `line` se lee del nodo original antes de mutar |
| RF2-2 | Coste de pared de la medición (~25 swaps × mvn) | `-Dtest` + `-o` + sin `clean` (ya en `maven.py`); conjunto-señal ≤30; es una corrida de verificación, no un benchmark |
| RF2-3 | Un mutante deja el sandbox sucio y contamina el siguiente | `ws.reset()` (git restore+clean) tras cada swap, ya probado en F1; el test-semilla va commiteado para sobrevivir al reset |
| RF2-4 | Explosión de mutantes ROR (5 por sitio) hace la medición lenta | Techo configurable; si crece, ROR a solo complemento+frontera (`==`↔`!=`, `<`↔`>=`, `<`↔`<=`) en vez de los 5; se decide con el conteo real |
| RF2-5 | Mutantes duplicados (dos operadores producen el mismo texto) inflan el conjunto | Dedup por hash del `.java` mutado en `mutation.py` antes de congelar |
| RF2-6 | El fat jar añade tiempo/complejidad al build de la imagen | `maven-assembly-plugin` es estándar; se cachea como capa; el tool cambia poco |

---

## 9. Orden de implementación

1. `mutap_java/java_tools/` (pom + `FocalMethodMutator.java`); compilar el jar; probarlo **fuera del contenedor no** (necesita JDK/JavaParser) → probarlo en un contenedor ad-hoc sobre `Strings.java`, inspeccionar el manifiesto y un par de mutantes a mano.
2. `model.py`: enum `MutantVerdict`.
3. `mutation_score.py::classify_mutant` + `test_mutation_score.py` (host-only, rojo→verde sin Maven) — compuerta 7a.
4. `mutation.py`: invocación del jar + filtro de nonatos + dedup + congelado.
5. `mutation_score.py`: bucle de swap+medición reusando F1.
6. `gate_f2.py` + wiring del Dockerfile (build del jar) y entrypoint (`gate-f2`); primera corrida real; localizar los 3 mutantes hand-picked y afinar hasta pasar la tabla §7.
7. Actualizar este doc con la §10 de ejecución; commit **sin coautoría**.

---

## 10. Detalles de implementación — qué se ejecutó realmente

Las secciones 1-9 son el plan; esta narra la ejecución (2026-07-22/23), con el mismo patrón que [FASE_0_ENTORNO.md](FASE_0_ENTORNO.md) §8 y [FASE_1_ARNES.md](FASE_1_ARNES.md) §10.

### 10.1 Orden de implementación seguido

Se siguió literalmente el §9: `FocalMethodMutator.java` + `pom.xml` primero, validados **en un contenedor ad-hoc** (fuera del Dockerfile aún) contra el `Strings.java` real antes de escribir una sola línea de Python — exactamente lo que pedía el paso 1 ("probarlo en un contenedor ad-hoc… inspeccionar el manifiesto y un par de mutantes a mano"). Luego `MutantVerdict` en `model.py`, `classify_mutant`/`compute_ms` con su unit test (compuerta 7a, 11 chequeos), `mutation.py` (invocación del jar + dedup + filtro de nonatos), `mutation_score.py::measure` (el bucle real), `gate_f2.py`, y finalmente el cableado del Dockerfile/entrypoint.

### 10.2 El mutador, validado antes de integrarlo

Contra `Strings.isNumber` real generó **35 mutantes** — exactamente la cuenta que predije en el plan (6 sitios ROR×5 + 2 LCR + 1 COD + 2 INC). La validación ad-hoc (antes de tocar el pipeline Python) confirmó dos cosas por separado con `javac` aislado:

- `LexicalPreservingPrinter` funciona como se diseñó: el `diff` entre el original y `mutant_m028.java` (`decimal == 1` → `!= 1`) cambia **exactamente una línea** (la 120), cero reformateo colateral — validando la decisión de re-parsear en dos pasadas en vez de clonar el AST (RF2-1).
- El mutador genera, sin querer pero correctamente, **mutantes ROR que no compilan**: `s == null` (comparación `String` contra `null`) mutado a `<`, `<=`, `>`, `>=` produce `bad operand types for binary operator '<'` en los cuatro casos (Java no define operadores relacionales de orden para tipos referencia). Confirma que el filtro de nonatos (§4) no era una precaución teórica — el propio conjunto de operadores v1 (ROR pleno, "todos los otros 5", sin conciencia de tipo) genera nonatos reales de forma predecible.

### 10.3 Un obstáculo real, ajeno a la lógica de mutación

El primer intento de build falló con un error de parseo XML: `in comment after two dashes (--) next character must be > not`. Causa: el comentario de cabecera de `mutap_java/java_tools/pom.xml` usaba `--` como separador de frase dentro de un comentario XML (`<!-- ... -- ... -->`), y XML prohíbe `--` dentro del cuerpo de un comentario (solo puede aparecer inmediatamente antes de `-->`). Se corrigió reescribiendo esas frases sin doble guion. Un recordatorio de que "es Java pero el contenedor es XML" tiene sus propias reglas — no relacionado con JavaParser ni con Maven, simplemente XML siendo estricto.

### 10.4 Resultado de la compuerta

```
GATE-F2 PASS (8/8 checks)   -- primer intento real, sin iteración
```

De los 35 mutantes generados, el filtro de nonatos descartó exactamente los 4 previstos en §10.2 (los ROR inválidos de `s == null`), dejando **31 mutantes medidos**. `MS = 0.7407...` contra la suite semilla del `FixtureLLM` (5 aserciones de `isNumber.java`) — cifra que no se perseguía como objetivo, solo se registró como lo que esa suite concreta logra.

Los tres mutantes elegidos a mano recibieron **exactamente** el veredicto predicho desde el código, localizados por `(operator, line, mutated)` como pedía el diseño (no por ID — la búsqueda robusta importó: al verbalizar el plan en la conversación previa a la implementación se cometió un desliz de lectura manual de la tabla, "m011" en vez de "m009"; el código nunca dependió de ese número y encontró el mutante correcto igual):

| Mutante real | Predicción | Resultado |
|---|---|---|
| `m028`: `decimal == 1` → `!= 1` (L120) | KILLED | **KILLED** ✓ |
| `m009`: `s.length() == 0` → `<= 0` (L112) | SURVIVED (equivalente) | **SURVIVED** ✓ |
| `m020`: `i < s.length()` → `<= s.length()` (L116) | PROBLEMATIC | **PROBLEMATIC** ✓ |

Repetido una segunda vez de punta a punta (regenerar mutantes, medir MS): **mismo resultado exacto** (`MS = 0.7407407407407407`, mismos 8/8), confirmando que el pipeline es determinista. Verificación de aislamiento tras ambas corridas: el `pom.xml` de Zappos en el host sigue con sus 2 menciones de `evosuite` y 2 de `jupiter`, `src/test/java/com/zappos/json/util/` no existe fuera del sandbox, la línea `decimal == 1` del `Strings.java` original permanece intacta, y no quedó ningún `work/` residual.

El `signal_set.json` y el `mutation_score.json` de esa corrida se congelaron como evidencia real en `mutap_java/tests/fixtures/mutation/` (mismo criterio que el XML de Surefire congelado en F1).

### 10.5 Ficheros nuevos de esta fase

```
mutap_java/
  java_tools/
    pom.xml                                    (módulo Maven propio, fat jar)
    src/main/java/mutap/FocalMethodMutator.java
  mutation.py · mutation_score.py · gate_f2.py
  maven.py           (+ compile_only(), reutilizado por el filtro de nonatos)
  model.py           (+ enum MutantVerdict)
  tests/
    test_mutation_score.py
    fixtures/mutation/
      signal_set_isnumber.json · mutation_score_isnumber.json · README.md
docker/
  Dockerfile          (+ build del jar en la imagen)
  entrypoint.sh        (+ comando `gate-f2`)
```

---

*F2 planificada el 2026-07-22 sobre el fuente real de `Strings.isNumber` (líneas 112-125, puntos de mutación enumerados) y el `pom.xml` de `Java_Analyzer` como referencia. Implementada y verificada el 2026-07-23: `GATE-F2 PASS (8/8)` en el primer intento real, repetido con resultado idéntico, host verificado intacto.*
