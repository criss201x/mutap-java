# Fase 3 — Behavior repair (Intended Behavior Repair): plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §6.1 (fila F3 del §12), continuación de [FASE_2_MUTANTES.md](FASE_2_MUTANTES.md). Fija el diseño del **separador de aserciones** y del **reparador de comportamiento** que reproduce el `IntendedBehaviorFixer` de MuTAP (Alg. 3, líneas 20-28) sobre Java. Las secciones 1-9 **planifican** F3; la sección 10 narra **la ejecución real** (2026-07-23/24).

**Compuerta de salida de F3** (del plan general): los casos de control (valor de aserción divergente → corregido; aserción que lanza excepción → descartada) quedan registrados en `repairs.jsonl`, y el test reconstruido pasa contra el PUT original — **evidencia directa del patrón de verificación 1**. **Estado: `GATE-F3 PASS (10/10)`, repetido con resultado idéntico** — ver §10.4.

---

## 1. Objetivo y alcance

**Qué construye F3:** el mecanismo que convierte los tests crudos del LLM en **oráculos de regresión**. MuTAP asume que *el PUT es la especificación*: ejecuta cada aserción contra el PUT original y, si el valor esperado no coincide con la salida real, lo corrige (no lo descarta); si la aserción lanza una excepción, la elimina. Es el paso que hace que MuTAP funcione **sin documentación** del PUT, y su límite conocido (§5.4 del paper): es ciego a bugs que ya existían en el PUT.

**Dentro del alcance:**
- Herramienta Java `AssertionSplitter` (JavaParser): separa un método de test en una **clase-sonda** con un `@Test` por aserción (prefijo compartido + una aserción), para obtener el veredicto de todas de una sola pasada de Surefire.
- Herramienta Java `AssertionRepairer` (JavaParser): reconstruye el método aplicando keep / flip / rewrite / discard por aserción, con formateo de literal **dirigido por el tipo del AST** (no por `.split('==')` como el original).
- `behavior_repair.py`: orquesta split → correr sondas contra el **PUT original** (reutiliza el arnés de F1) → construir el plan de reparación → reconstruir → `repairs.jsonl` + IUT.
- Casos de control sobre `isNumber` que ejercitan las tres rutas (flip booleano, rewrite de valor, discard por excepción) + el keep.

**Fuera del alcance:**
- Prompt aumentado, bucle, regeneración de tests "problemáticos" → F4 (F3 solo deja el *hook*: si ninguna sonda sobrevive, se marca para regenerar).
- Aserciones no primitivas (tipos sin `toString` legible): límite explícito de v1, el mismo que MuTAP declara (§4).
- Minimización greedy → F6.

---

## 2. Decisiones de F3

### D3.1 — Split y repair como operaciones de AST (Java), no de strings

MuTAP parte las aserciones con `.split('==')` y reconstruye por concatenación de strings (`Sematic_err_correction.py`), lo que el propio informe (§13) marca como frágil (multilínea, `==` dentro de strings, múltiples comparadores). El plan (§6.1) ya decidió usar AST. Concreción: **dos clases nuevas en el jar de `java_tools`** (el mismo fat jar de F2, que pasa a alojar varias herramientas — se renombra `mutator.jar` → `javatools.jar` y se invocan por `java -cp javatools.jar mutap.<Clase>`; el `-cp` ignora el `Main-Class` del manifiesto):

- `AssertionSplitter`: método de test → clase-sonda + manifiesto JSON (una entrada por aserción: `{index, probe_method, kind, assertion_src}`).
- `AssertionRepairer`: método de test + plan de reparación JSON → método reconstruido.

El lado Python nunca manipula el código Java como texto; solo orquesta y lee Surefire (que ya parsea desde F1).

### D3.2 — Las sondas se corren contra el PUT ORIGINAL, reutilizando el arnés de F1

A diferencia de F2 (que hace swap de mutantes), F3 mantiene la clase focal **prístina**: inyecta la clase-sonda, compila y ejecuta con `maven.compile_and_test` (F1, sin cambios), y lee los veredictos por-testcase. Una sola pasada de Surefire da el veredicto de todas las aserciones a la vez — una **ventaja sobre MuTAP**, que lanzaba N subprocesos (uno por assert). Reutiliza `maven`, `surefire`, `shell`, `sandbox`.

### D3.3 — Este mecanismo invierte a propósito el ocultamiento de ChatTester (ya habilitado en F1)

ChatTester **oculta** `expected vs actual` del `AssertionError` (para forzar razonamiento desde la intención y evitar oráculos tautológicos). El behavior repair de MuTAP necesita exactamente lo contrario: el valor real observado, para reanclar el literal esperado a la salida del PUT. Nuestro `surefire.py` (F1) ya **conserva** ese valor sin máscara (decisión tomada y probada en F1: `extract_expected_actual`). F3 es donde ese valor se **usa**. Tener ambas políticas sobre el mismo arnés es un resultado citable para la investigación de oráculos (plan §6.1).

### D3.4 — Alcance v1: aserciones primitivas (booleano / numérico / char / String literal)

`isNumber` devuelve `boolean`, así que la suite semilla son `assertTrue`/`assertFalse` → la ruta natural es el **flip**. La ruta de **rewrite de valor** (`assertEquals(literal, expr)`) se ejercita con `assertEquals(true, isNumber(...))`, cuyo mensaje `expected:<true> but was:<false>` da el valor real. El formateo del nuevo literal lo hace `AssertionRepairer` mirando el **tipo del literal original** en el AST (BooleanLiteral→boolean, IntegerLiteral→int, CharLiteral→char, StringLiteral→string entrecomillado). Kinds no soportados (`assertNull`, `assertSame`, `fail`, …) que fallen → **discard** en v1 (mismo criterio "primitivo" de MuTAP §5.4). Fallback documentado para v2: sonda con `System.out.println(expr)` + captura de stdout, el mecanismo literal de MuTAP.

---

## 3. `AssertionSplitter`

**Invocación:** `java -cp javatools.jar mutap.AssertionSplitter <TestMethod.java-or-source> <focalClassSimpleName> <outDir>`
(recibe el **método** de test ya inyectado en un shell mínimo, o el cuerpo; se decide en implementación pasarle el archivo de test completo del shell para tener package/imports).

**Qué hace:** parsea el método, recorre sus statements en orden, y clasifica cada uno como **aserción** (un `MethodCallExpr` cuyo nombre ∈ {`assertTrue`,`assertFalse`,`assertEquals`,`assertNull`,`assertNotNull`,`assertSame`,`assertArrayEquals`,`fail`}) o **prefijo** (todo lo demás: declaraciones, setups). Emite:

- **clase-sonda** `<Class>ProbeTest.java`: por cada aserción `i`, un método `@Test probe_<NNN>()` = (todos los statements de **prefijo que preceden** a la aserción `i`, en orden) + (la aserción `i`). Aserciones distintas a `i` se excluyen → cada aserción se evalúa aislada, que es el "corre cada assert individualmente" de MuTAP. Para `isNumber` (sin prefijo), cada sonda = una aserción.
- **manifiesto JSON** por stdout: `[{index, probe_method, kind, assertion_src}]`.

`kind` ∈ {`TRUE`,`FALSE`,`EQUALS`,`OTHER`} guía cómo interpreta Python un fallo (§4).

---

## 4. Política de reparación (veredicto de la sonda → acción)

Corridas las sondas contra el PUT original, por cada aserción:

| Veredicto sonda (Surefire) | kind | Acción | Aserción final |
|---|---|---|---|
| PASS | cualquiera | **KEEP** | sin cambios |
| ASSERT_FAIL | TRUE | **FLIP** | `assertTrue(e)` → `assertFalse(e)` |
| ASSERT_FAIL | FALSE | **FLIP** | `assertFalse(e)` → `assertTrue(e)` |
| ASSERT_FAIL | EQUALS | **REWRITE** | `assertEquals(lit, e)` → `assertEquals(<was>, e)` con `<was>` de `expected:<…> but was:<was>` |
| ASSERT_FAIL | OTHER | **DISCARD** | eliminada (no reparable en v1) |
| RUNTIME_ERROR | cualquiera | **DISCARD** | eliminada (la aserción o su prefijo lanzó) |
| infra_error / timeout | — | **DISCARD** | eliminada |

**Invariante que valida todo el mecanismo:** tras aplicar el plan, el método reconstruido (KEEP + FLIP + REWRITE, sin los DISCARD) **pasa contra el PUT original** — porque cada aserción quedó alineada con la salida real del PUT. Es la propiedad de "oráculo de regresión" y la comprobación más fuerte de que el behavior repair funcionó.

Caso límite: si **todas** las aserciones se descartan, el IUT queda vacío → se marca `regenerate=True` (hook para F4; en F3 solo se reporta).

---

## 5. `AssertionRepairer`

**Invocación:** `java -cp javatools.jar mutap.AssertionRepairer <TestSource.java> <plan.json> <outFile>`
**Plan:** `[{index, action: KEEP|FLIP|REWRITE|DISCARD, new_value?}]` (new_value = el `<was>` crudo, solo para REWRITE).

**Qué hace:** parsea el test, recorre las aserciones **en el mismo orden** que el splitter (contrato: mismo recorrido AST), y:
- KEEP: nada.
- FLIP: cambia el nombre del `MethodCallExpr` (`assertTrue`↔`assertFalse`).
- REWRITE: reemplaza el **primer argumento** (el literal esperado) por un nodo literal nuevo, **formateado según el tipo del argumento original**: `BooleanLiteralExpr`→parsea `new_value` como boolean; `IntegerLiteralExpr`→int; `CharLiteralExpr`→char; `StringLiteralExpr`→string (entrecomillado y escapado por JavaParser). Si el tipo no es un literal reconocible → se degrada a DISCARD (defensivo).
- DISCARD: elimina el statement.

Imprime el método reconstruido con `LexicalPreservingPrinter` (mismo criterio que el mutador: cambios mínimos, formato preservado).

Convención (fiel a MuTAP `assert f(x) == y`): en `assertEquals` el **primer** argumento es el esperado (literal) y el segundo la expresión bajo prueba. Es una heurística; se documenta como límite de v1.

---

## 6. `behavior_repair.py` + `repairs.jsonl`

```
repair(test_method_src, focal_class, ws) -> (iut_src, repairs, regenerate):
  1. AssertionSplitter(test) -> probe_class + manifest        # Java, 1 call
  2. inyectar probe_class en el shell; maven.compile_and_test contra el PUT ORIGINAL   # F1
  3. por cada aserción: mapear (veredicto sonda, kind) -> acción (§4);
     si REWRITE, extraer <was> de surefire (ya lo hace extract_expected_actual, F1)
  4. AssertionRepairer(test, plan) -> iut_src                 # Java, 1 call
  5. emitir repairs.jsonl: {index, assert_original, verdict, action, assert_final}
```

Dos llamadas Java por reparación (split + repair), Python solo orquesta y lee Surefire. `repairs.jsonl` es la **evidencia del patrón 1**: por cada aserción, qué se hizo y el antes/después. En F4, `behavior_repair.repair` se aplica al output crudo del LLM (→ IUT) y a cada AUT antes de medir MS; en F3 se prueba standalone con casos de control.

---

## 7. Módulos y correspondencia

| Nuevo | Rol | Referencia / reutiliza |
|---|---|---|
| `java_tools/…/mutap/AssertionSplitter.java` | test → clase-sonda + manifiesto | JavaParser; concepto: `check_test_oracle_sematic` split de MuTAP, con AST |
| `java_tools/…/mutap/AssertionRepairer.java` | test + plan → reconstruido | JavaParser + `LexicalPreservingPrinter` (como el mutador de F2) |
| `mutap_java/behavior_repair.py` | orquestación split→sondas→plan→repair | reutiliza `maven`,`surefire`,`shell`,`sandbox` de F1 |
| `mutap_java/gate_f3.py` | compuerta F3 con casos de control | orquesta §8 |
| `mutap_java/tests/test_behavior_repair.py` | plan de reparación desde veredictos (host-only) | estilo F1/F2 (sin Maven) |
| `java_tools/pom.xml` | `finalName` `mutator`→`javatools`; sin `mainClass` obligatorio | — |
| `mutation.py`, `Dockerfile` | actualizar la ruta del jar renombrado | — |

Enum nuevo en `model.py`: `RepairAction = KEEP | FLIP | REWRITE | DISCARD`.

---

## 8. La compuerta F3

Dos capas, como F1/F2:

**8a — unit test host-only** (`test_behavior_repair.py`): la función pura que mapea (veredicto de sonda, kind) → `RepairAction` y extrae el `<was>`, con `HarnessResult`/manifiestos sintéticos. Cubre las 6 filas de la tabla §4.

**8b — compuerta real en contenedor** (`gate-f3`): un método de test de control sobre `isNumber` con **una aserción de cada tipo**, cuyo destino razoné del código (`isNumber("123")=true`, `isNumber("12.3.4")=false`):

```java
@Test public void controlTest() {
    assertTrue(Strings.isNumber("123"));            // correcta            -> KEEP
    assertTrue(Strings.isNumber("12.3.4"));         // divergente (es false) -> FLIP a assertFalse
    assertEquals(true, Strings.isNumber("12.3.4")); // divergente          -> REWRITE a assertEquals(false, ...)
    assertTrue(Strings.isNumber("abc".substring(10))); // lanza SIOOBE     -> DISCARD
}
```

| # | Chequeo de aceptación (en contenedor) |
|---|---|
| 1 | El splitter produce 4 sondas; el manifiesto clasifica kinds TRUE/TRUE/EQUALS/TRUE |
| 2 | Sondas contra el PUT original: KEEP, FLIP, REWRITE(`<was>`=`false`), DISCARD — coinciden con lo predicho |
| 3 | `repairs.jsonl` tiene 4 entradas con el antes/después correcto (assertTrue→assertFalse; assertEquals(true→false); la que lanza, ausente del final) |
| 4 | El método reconstruido (3 aserciones: keep+flip+rewrite) **compila y PASA** contra el PUT original — el invariante de oráculo de regresión |
| 5 | Host intacto; `out/f3-gate/<ts>/` con clase-sonda, plan, `repairs.jsonl`, IUT reconstruido, meta |
| 6 | (8a) unit test de la política en verde, host-only |
| 7 | **No-regresión**: `gate-f1` y `gate-f2` siguen pasando tras el rename del jar |

El caso de control es deliberadamente adverso (el LLM "no comete" errores tan claros por sí solo): inyectarlos garantiza ejercitar las tres rutas de reparación de forma determinista, tal como pide el plan §9 (patrón 1).

---

## 9. Riesgos específicos de F3

| # | Riesgo | Mitigación |
|---|---|---|
| RF3-1 | El rename `mutator.jar`→`javatools.jar` rompe `gate-f2` por una referencia olvidada | Solo 2 sitios (`mutation.py`, `Dockerfile`); chequeo #7 de la compuerta re-corre gate-f2; grep de `mutator.jar` tras el cambio |
| RF3-2 | El splitter y el repairer recorren las aserciones en orden distinto → el plan se aplica a la aserción equivocada | Contrato explícito: ambos usan `findAll(MethodCallExpr)` filtrado por nombre de aserción, mismo orden AST; unit/gate lo verifican por el antes/después |
| RF3-3 | `assertEquals(expr, literal)` (argumentos invertidos respecto a la convención) → rewrite del argumento equivocado | v1 asume esperado-primero (convención MuTAP); documentado; el splitter puede marcar `kind=OTHER` si ningún argumento es literal → DISCARD defensivo |
| RF3-4 | `<was>` de un `ComparisonFailure` de String viene con corchetes de diff (`<[abc]>`) | `extract_expected_actual` (F1) ya los quita; probado con fixture `synthetic_comparison_failure.xml` |
| RF3-5 | Una excepción en el **prefijo** (no en la aserción) invalida sondas que compartían ese prefijo | Cada sonda incluye solo el prefijo que precede a *su* aserción; si ese prefijo lanza, la sonda da RUNTIME_ERROR → DISCARD de esa aserción, correcto |
| RF3-6 | Reconstruir un método con todas las aserciones descartadas deja un `@Test` vacío | Se detecta (`regenerate=True`) y se reporta; en F3 el caso de control garantiza supervivientes |

---

## 10. Orden de implementación

1. Rename del jar (`javatools`), actualizar `mutation.py`+`Dockerfile`, rebuild, **re-correr gate-f2** (no-regresión antes de añadir nada).
2. `AssertionSplitter.java`; validar en contenedor ad-hoc sobre el método de control, inspeccionar clase-sonda + manifiesto a mano.
3. `model.py`: enum `RepairAction`. Política pura (veredicto→acción) + `test_behavior_repair.py` (compuerta 8a, host-only, rojo→verde sin Maven).
4. `AssertionRepairer.java`; validar en contenedor ad-hoc con un plan escrito a mano.
5. `behavior_repair.py`: el pipeline completo reusando F1.
6. `gate_f3.py` + entrypoint (`gate-f3`); primera corrida real; afinar hasta pasar la tabla §8.
7. Actualizar este doc con la §10 de ejecución; commit **sin coautoría**.

---

## 10. Detalles de implementación — qué se ejecutó realmente

Las secciones 1-9 son el plan; esta narra la ejecución (2026-07-23/24), con el mismo patrón que las fases anteriores.

### 10.1 Orden seguido, y una simplificación real respecto al plan

Se siguió el §10: rename del jar + no-regresión primero, `AssertionSplitter` validado ad-hoc, política pura + test unitario, `AssertionRepairer` validado ad-hoc, `behavior_repair.py`, `gate_f3.py`.

**Una simplificación de diseño surgida al implementar:** el plan (§3/§5) imaginaba que ambas herramientas Java leyeran/escribieran **archivos de test completos** (con package, imports, clase envolvente). En la implementación resultó innecesario: `AssertionSplitter` y `AssertionRepairer` operan sobre **una declaración de método suelta** (`StaticJavaParser.parseMethodDeclaration`, no `parse` de un `CompilationUnit`), exactamente el fragmento que `shell.py` ya sabe inyectar por su marcador `//TOFILL`. Esto evita que las herramientas nuevas necesiten conocer paquetes o nombres de clase, y hace que `behavior_repair.py` reutilice `shell.render_shell`/`shell.inject` de F1 sin ningún adaptador nuevo — una reducción de superficie, no una desviación del diseño (el contrato AST-only de D3.1 se mantiene intacto).

### 10.2 Un riesgo del plan resuelto en el diseño, no en depuración

El plan ya señalaba (RF3-2) que splitter y repairer debían recorrer las aserciones en el mismo orden. Al escribir el repairer, caí en la tentación de usar un predicado *más laxo* ("cualquier llamada suelta a método") que el splitter, lo cual habría reintroducido exactamente ese riesgo la primera vez que un prefijo incluyera una llamada no-aserción. Se corrigió **antes de compilar nada**, extrayendo `AssertionKinds` — una clase de ~15 líneas con el conjunto de nombres de aserción y `kindOf()`, usada por ambas herramientas — de modo que la propiedad "mismo criterio, mismo orden" queda garantizada por construcción, no por disciplina.

### 10.3 Ambas herramientas, validadas ad-hoc antes de integrarlas

Mismo método que F2: contenedor descartable, sin tocar el pipeline Python todavía.

- `AssertionSplitter` contra el método de control real produjo exactamente lo predicho: 4 aserciones, kinds `TRUE/TRUE/EQUALS/TRUE`.
- `AssertionRepairer` con un plan escrito a mano (`KEEP, FLIP, REWRITE("false"), DISCARD`) reconstruyó el método **perfectamente**: la aserción correcta intacta, `assertTrue`→`assertFalse`, `assertEquals(true,…)`→`assertEquals(false,…)`, y la que lanza excepción **desaparecida por completo**. Confirmó además que `LexicalPreservingPrinter.setup()` funciona correctamente sobre una `MethodDeclaration` suelta (no solo sobre `CompilationUnit`, como ya se sabía de F2) — una suposición de diseño que quedó validada, no solo asumida.

### 10.4 El único fallo real fue en el chequeo de la compuerta, no en el mecanismo

La primera corrida de `gate-f3` dio 9/10: todo el pipeline de split→sondas→decisión→reconstrucción coincidió con lo predicho, pero el chequeo final (`IUT PASSES against the PUT original`) falló. La causa no fue un bug de `behavior_repair.py`: el IUT reconstruido es **un solo** método `@Test` con las 3 aserciones supervivientes como statements dentro de él (la misma forma que el método original), así que Surefire reporta **un único** `<testcase>` — no uno por aserción, esa granularidad solo existe en la clase-sonda que construye el splitter. Mi chequeo asumía `len(testcases) == 3`, heredando sin pensarlo la forma de la clase-sonda. Corregido a `len(testcases) == 1` + veredicto `PASS`, y confirmado con el XML real de Surefire que el único testcase, en efecto, pasó limpio (sin `<failure>` ni `<error>`).

```
GATE-F3 PASS (10/10 checks)
```

Repetida una segunda vez de punta a punta: mismo resultado exacto. No-regresión verificada explícitamente: `gate-f1` (10/10) y `gate-f2` (8/8, mismos mutantes `m028`/`m009`/`m020`) siguen pasando tras el rename del jar a `javatools.jar`. Host verificado intacto tras todas las corridas (pom original con sus 2 menciones de `evosuite`/`jupiter`, `src/test/java/.../util/` inexistente fuera del sandbox, línea `decimal == 1` intacta, sin `work/` residual).

El `repairs.jsonl`, el `repair_result.json` y el `IUT.java` de esa corrida se congelaron como evidencia real en `mutap_java/tests/fixtures/repair/` — es, literalmente, la evidencia del patrón de verificación 1 que pedía el plan general.

### 10.5 Ficheros nuevos de esta fase

```
mutap_java/
  java_tools/src/main/java/mutap/
    AssertionKinds.java        (fuente única de verdad: qué es una aserción, compartida)
    AssertionSplitter.java
    AssertionRepairer.java
    FocalMethodMutator.java    (sin cambios funcionales; jar renombrado)
  java_tools/pom.xml           (finalName mutator -> javatools; sin mainClass fijo)
  javatools_client.py          (cliente compartido: resuelve el jar, invoca por -cp)
  mutation.py                  (usa javatools_client en vez de invocar java -jar directo)
  behavior_repair.py · gate_f3.py
  model.py                     (+ enum RepairAction)
  tests/
    test_behavior_repair.py
    fixtures/repair/
      repairs_isnumber.jsonl · repair_result_isnumber.json · IUT_isnumber.java · README.md
docker/
  Dockerfile     (referencia al jar actualizada a javatools.jar)
  entrypoint.sh  (+ comando gate-f3)
```

---

*F3 planificada el 2026-07-23 sobre el fixture semilla real de `isNumber` (assertTrue/assertFalse), el formato verificado del mensaje de Surefire (`expected:<false> but was:<true>`) y el estado del jar de `java_tools` de F2. Implementada y verificada el 2026-07-24: `GATE-F3 PASS (10/10)`, repetido con resultado idéntico, sin regresión en F1/F2, host verificado intacto.*
