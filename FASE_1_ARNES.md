# Fase 1 — Arnés mínimo sin LLM: plan y decisiones

Companion de [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) §12 (fila F1), continuación de [FASE_0_ENTORNO.md](FASE_0_ENTORNO.md). Las secciones 1-9 **planifican** F1 (decisión arquitectónica central, diseño de cada módulo, sondas de la compuerta, riesgos); la sección 10 narra **la ejecución real** (2026-07-21/22), con dos obstáculos no previstos y su resolución.

**Compuerta de salida de F1** (del plan general): con sondas sintéticas (pasa / falla-por-aserción / lanza-excepción), la clasificación pass/failure/error y la extracción de `expected/but was` son correctas, sobre el sujeto real (Zappos) dentro del contenedor. **Estado: `GATE-F1 PASS (10/10)`** — ver §10.3.

---

## 1. Objetivo y alcance

**Qué construye F1:** la tubería *inyectar test → compilar → ejecutar → clasificar veredictos* funcionando de punta a punta sobre `Strings.isNumber` (Zappos), **sin ningún LLM** (ni siquiera el fixture: las sondas de la compuerta son deterministas y específicas). Es el esqueleto sobre el que F2 montará mutantes, F3 el behavior repair y F4 el bucle.

**Dentro del alcance:**
- Shell JUnit4 plano y su inyección en `src/test/java` del sandbox.
- Ejecutor Maven en dos fases (`test-compile`, `test`) acotado con `-Dtest`, con timeout y veredicto por código de salida.
- Parser de Surefire **sin máscara de aserciones** (la inversión deliberada de ChatTester, §6.1 del plan): veredicto por `<testcase>` + tipo + mensaje + línea + extracción `expected/actual`.
- Cargador mínimo de RepoData con re-base de rutas (mata la inquietud I4).
- Sandbox programático (versión Python de lo que `bootstrap.sh` hace en shell).
- Convención de artefactos en `out/` (empieza aquí, la heredan F2–F5).

**Fuera del alcance (explícito):**
- Parsing estructurado de errores de compilación para prompts de reparación (`CompileInfo` de ChatTester) → **F4**. F1 solo necesita el binario "compiló / no compiló" + log crudo.
- Mutantes, MS, behavior repair, cualquier prompt → F2/F3/F4.
- El fixture `isNumber.java` como "test generado" → F2 (aquí las sondas son ad-hoc de la compuerta).

---

## 2. Decisión arquitectónica central (D1): el ejecutor se **reimplementa**, no se importa

El plan general (§2) preveía "extraer a módulo propio" las funciones de ChatTester (`adhoc_excute`, `TestINFO`). Al ir a hacerlo, tres hechos —dos descubiertos en F0— cambian el cómo:

1. **Los módulos de ChatTester tienen imports pesados a nivel de módulo.** `ChatGptTester.py` e `InitialPhrase_Experiment.py` hacen `import torch` y `from transformers import ...` en la cabecera. Importarlos arrastraría PyTorch/Transformers (gigabytes, GPU) a nuestra imagen para usar un parser de XML. Absurdo.
2. **No podemos versionar parches sobre su árbol.** `ChatTester/` es un repo git ajeno, embebido, ignorado por el nuestro (F0 §8.2). Cualquier modificación (quitar la máscara de aserciones, añadir timeout, parametrizar el literal `"Prompt2Testing"`) viviría solo en el disco local, invisible para nuestro historial y para cualquier replicador. Un experimento cuyo código crítico no está versionado no es reproducible.
3. **Las piezas que F1 necesita son pequeñas y todas requieren cambios de comportamiento.** El ejecutor necesita timeout y veredicto por `returncode` (el original usa `grep "BUILD SUCCESS"` y `os.chdir` global); el parser necesita **conservar** los valores de aserción que el original enmascara a propósito ([Compile_Test_INFO.py:352-356](../ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L352-L356)); la localización del XML de Surefire puede leerse de la ruta conocida `target/surefire-reports/` en vez de greppear el log.

**Decisión D1:** los módulos del arnés F1 se escriben en `mutap_java/` (nuestro repo, nuestra licencia), **usando ChatTester como referencia de comportamiento** (vía nuestro informe de arquitectura), no como código a copiar. La deuda ética queda saldada así: la *idea* del arnés se atribuye en `NOTICE` y en los docstrings ("behavioral reference: ChatTester's adhoc_excute"); el *código* es nuestro, escrito contra la especificación documentada. Esto además disuelve la inquietud I5 (el literal `"Prompt2Testing"`): nuestro parser nunca lo tuvo.

Consecuencia sobre el plan general: la fila "Ejecución Maven / Parser de Surefire" de la tabla §2 del plan pasa de "reutilizar con cambios" a "reimplementar con referencia". La reutilización **conceptual** de ChatTester sigue intacta (patrón de dos fases, sandbox transaccional, shell + inyección, criterio de veredictos); lo que cambia es el vehículo. Para F4 se re-evaluará lo mismo respecto a `CompileInfo` (probablemente misma conclusión).

---

## 3. Diseño de módulos

Todos en `mutap_java/`, Python puro (stdlib + nada nuevo; `lxml` ya está para el strip). Correspondencia con el código de referencia:

| Módulo nuevo | Referencia de comportamiento | Qué cambia respecto a la referencia |
|---|---|---|
| `model.py` — dataclasses y enums de veredictos | los dicts ad-hoc de ChatTester (`{"Compile":0/1,"Test":0/1}`, `TEST_INFO_dict`) | tipos explícitos: `Verdict = PASS \| ASSERT_FAIL \| RUNTIME_ERROR \| SKIPPED`, `PhaseResult`, `TestCaseResult`, `HarnessResult`; serializables a JSON |
| `subject.py` — cargador RepoData + re-base de rutas | `read_INFO` / `DriveTest_Info` ([ChatGptTester.py:173-197](../ChatTester/ExperimentCode/ChatGptTester.py#L173-L197)) | solo los campos que usamos; re-basa `project_path`/`TestInfo` de `/Users/zhi/…` al sandbox (inquietud I4); sin `os.chdir` |
| `sandbox.py` — workspace transaccional | patrón `git add/commit … restore/clean` + nuestro `bootstrap.sh` | context manager `open_subject(name) → Workspace` con `.reset()`; copia RO→`/work`, strip de EvoSuite, git init/commit; teardown borra `/work` |
| `shell.py` — shell JUnit4 plano + inyección | `TestCodeShell` EvoSuite + `file_write` ([InitialPhrase_Experiment.py:159-181](../ChatTester/ExperimentCode/InitialPhrase_Experiment.py#L159-L181)) | shell propio mínimo (ver §4) en vez del esqueleto EvoSuite; escribe en `src/test/java/<pkg>/`; sin doble escritura GeneratedTest/proyecto (una sola fuente + copia a `out/`) |
| `maven.py` — ejecutor dos fases | `adhoc_excute` / `Compile_Test_sub_unit` ([ChatGptTester.py:355-485](../ChatTester/ExperimentCode/ChatGptTester.py#L355-L485)) | `subprocess.run(cwd=…)` sin `os.chdir`; **timeout** (default 120 s, inquietud I6); veredicto por `returncode` en vez de `grep "BUILD SUCCESS"`; `-Dtest=<Clase>` siempre; `-o` offline con fallback online opcional; skips de plugins de release como en `bootstrap.sh` |
| `surefire.py` — parser de reports | `TestINFO.TetsINFO_deal` ([Compile_Test_INFO.py:300-365](../ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py#L300-L365)) | lee el XML directamente de `target/surefire-reports/TEST-<pkg>.<Clase>.xml` (sin greppear el log); **sin máscara**: conserva mensaje completo y extrae `expected`/`actual`; distingue `<failure>` (aserción) de `<error>` (runtime) de `<skipped>`; línea del fallo desde el stack trace como el original |
| `gate_f1.py` — escenario de compuerta | — (nuevo) | orquesta §6; falla con exit code ≠0 si algún veredicto no coincide |

Estimación: ~550 líneas Python + ~60 de sondas/fixtures de test. Unit tests con XMLs enlatados (generados por la primera corrida real y commiteados como fixtures nuestros) para que el parser sea testeable sin Maven.

### Modelo de datos (contrato entre módulos, JSON-serializable)

```python
class Verdict(Enum): PASS; ASSERT_FAIL; RUNTIME_ERROR; SKIPPED

@dataclass
class TestCaseResult:
    method: str                  # p.ej. "probe_assert_values"
    verdict: Verdict
    failure_type: str | None     # "java.lang.AssertionError" | "org.junit.ComparisonFailure" | excepción
    message: str | None          # SIN máscara — mensaje completo de JUnit
    expected: str | None         # extraído de "expected:<X> but was:<Y>" si existe
    actual: str | None
    error_line: int | None       # línea en NUESTRA clase de test (del stack trace)

@dataclass
class HarnessResult:
    compiled: bool
    compile_log: Path
    test_log: Path | None
    testcases: list[TestCaseResult]   # vacío si no compiló
    infra_error: str | None           # timeout de mvn, XML ausente, deps rotas…
```

`infra_error` es la tercera vía que el original no distinguía bien: *"Maven falló por algo que no es ni el test ni la compilación del test"*. Mantenerla separada evita contaminar los veredictos científicos con fallos de infraestructura — el equivalente F1 del "problemático" de MuTAP.

---

## 4. Diseño del shell JUnit4 plano

Datos confirmados del sujeto (RepoData + pom): JUnit **4.12**, paquete `com.zappos.json.util`, clase focal `src/main/java/com/zappos/json/util/Strings.java`, `Junit_version: 4`.

```java
package com.zappos.json.util;              // mismo paquete que la clase focal:
                                            // acceso natural, sin import de la focal
import org.junit.Test;
import static org.junit.Assert.*;
// + Test_import del RepoData si la focal lo requiere (isNumber: no necesita más)

public class StringsMutapTest {            // convención: <ClaseFocal>MutapTest —
    //TOFILL                                // no colisiona con nada (src/test vacío)
}
```

- El marcador `//TOFILL` (sin el typo `TOFILLL` del original) se sustituye por uno o más métodos `@Test` — en F1, las sondas; desde F2, la salida del `FixtureLLM`/LLM.
- Se escribe en `<sandbox>/src/test/java/com/zappos/json/util/StringsMutapTest.java` y una copia de auditoría en `out/<run>/`.
- `-Dtest=StringsMutapTest` acota Surefire a esta clase; el nombre del XML resultante es determinista: `TEST-com.zappos.json.util.StringsMutapTest.xml`.
- Sin EvoSuite runner, sin scaffolding, sin `@RunWith` — JUnit 4 plano puro (decisión R4 del plan, ratificada en F0 al confirmar `src/test` vacío).

---

## 5. Diseño del ejecutor y árbol de decisión de veredictos

Dos invocaciones separadas (mantiene la separación compilar/ejecutar que F3/F4 necesitan):

```
1) mvn -o test-compile -Dcheckstyle.skip=true -Denforcer.skip=true -Dgpg.skip=true -Dmaven.javadoc.skip=true
      rc != 0  →  compiled=False  (log adjunto; ¿"COMPILATION ERROR" en log? sí→error de
                  compilación del test; no→infra_error)          [fin]
      rc == 0  →  compiled=True
2) mvn -o test -Dtest=StringsMutapTest <mismos skips>
      timeout           →  infra_error="timeout"                  [fin]
      XML no existe     →  infra_error="no surefire report"       [fin]
      XML existe        →  parsear por <testcase>  (rc es redundante aquí:
                           rc==0 ⇒ todos PASS; rc!=0 ⇒ habrá FAILURE/ERROR — se usa
                           como chequeo de consistencia, no como fuente de verdad)
```

Mapeo por `<testcase>` (el corazón que F2 reutilizará para muerto/superviviente y F3 para reparar/descartar):

| Contenido del `<testcase>` | Veredicto F1 | Uso futuro |
|---|---|---|
| sin hijos | `PASS` | mutante **sobrevive** (F2) / aserción se conserva (F3) |
| `<failure type="java.lang.AssertionError\|org.junit.ComparisonFailure">` | `ASSERT_FAIL` | mutante **muerto** (F2) / aserción a **reparar** con expected/actual (F3) |
| `<error type="...">` (cualquier excepción) | `RUNTIME_ERROR` | mutante **problemático** (F2) / aserción a **descartar** (F3) |
| `<skipped>` | `SKIPPED` | no esperado; se reporta como anomalía |

Extracción de valores (JUnit 4.12, formatos estables):
- `assertEquals` no-String → `<failure>` `java.lang.AssertionError` con `message="expected:<X> but was:<Y>"`.
- `assertEquals` String → `org.junit.ComparisonFailure`, `message="expected:<[a]> but was:<[b]>"` (con corchetes de diff).
- Regex única tolerante a ambos: `expected:<\[?(?P<exp>.*?)\]?> but was:<\[?(?P<act>.*?)\]?>` con `DOTALL`.
- `assertTrue/assertFalse` → `AssertionError` **sin mensaje** → `expected=actual=None`, veredicto `ASSERT_FAIL` igualmente (F3 los repara por volteo booleano, no por valor).

Timeout: el camino de timeout **no** se prueba con un `while(true)` en Maven (30–120 s por corrida de compuerta); se prueba a nivel de unidad del ejecutor con un comando lento (`sleep`) — mismo código, coste cero.

---

## 6. Las sondas de la compuerta (refinamiento: 4 + 1 escenarios)

El plan pedía 3 sondas; se amplía a 4 porque F3 distinguirá dos rutas de reparación (por valor y por volteo booleano) y conviene compuertar ambas extracciones desde ya. Todas operan sobre el `isNumber` real:

```java
@Test public void probe_pass() {                    // → PASS
    assertTrue(Strings.isNumber("123"));
}
@Test public void probe_assert_boolean() {          // → ASSERT_FAIL, sin valores
    assertTrue(Strings.isNumber("12.3.4"));         //   (isNumber devuelve false)
}
@Test public void probe_assert_values() {           // → ASSERT_FAIL, expected="false",
    assertEquals(false, Strings.isNumber("123"));   //   actual="true" extraídos
}
@Test public void probe_error() {                   // → RUNTIME_ERROR (NPE en el
    String s = null;                                //   PREFIJO, no en la aserción —
    assertTrue(s.length() > 0);                     //   previsualiza la regla F3 de
}                                                   //   sonda inválida)
```

*(Nota: `isNumber(null)` no sirve como sonda de error — la focal lo maneja con null-check y devuelve `false`. El NPE se provoca en código del propio test.)*

**Escenario 2 — error de compilación** (corrida aparte): inyectar un método con sintaxis rota (`assertTrue(Strings.isNumber("123")` sin cerrar) → el ejecutor debe devolver `compiled=False` con log, sin lanzar excepción ni contaminar veredictos. Barato de compuertar ahora; F4 lo necesitará.

**Tabla de aceptación de la compuerta** (todo debe cumplirse, dentro del contenedor):

| # | Chequeo |
|---|---|
| 1 | Escenario 1 compila; Surefire produce el XML esperado y el parser devuelve exactamente 4 testcases |
| 2 | `probe_pass → PASS`, `probe_assert_boolean → ASSERT_FAIL` (expected/actual = None), `probe_assert_values → ASSERT_FAIL` con `expected="false"`, `actual="true"`, `probe_error → RUNTIME_ERROR` con `failure_type` = NPE |
| 3 | `error_line` de las 3 sondas no-PASS apunta a una línea real de `StringsMutapTest.java` |
| 4 | Escenario 2 → `compiled=False`, `testcases=[]`, sin excepción Python |
| 5 | Unit test del timeout del ejecutor (con `sleep`) → `infra_error="timeout"` |
| 6 | El host queda intacto (pom y `src/test` originales sin cambios) y `out/<run>/` contiene log, XML, copia del test y `verdicts.json` |

---

## 7. Convención de artefactos `out/` (nace aquí)

```
out/f1-gate/<UTC-timestamp>/
    meta.json          # subject, git SHA de nuestro repo, imagen, params, duración
    StringsMutapTest.java          # lo que se inyectó (escenarios 1 y 2)
    mvn-compile.log  ·  mvn-test.log
    TEST-com.zappos.json.util.StringsMutapTest.xml   # copia del report
    verdicts.json      # HarnessResult serializado
    gate-result.json   # checklist §6 evaluado, PASS/FAIL por chequeo
```

Mismo esqueleto que usarán F2 (`signal_set.json`), F3 (`repairs.jsonl`) y F4 (`rounds.jsonl`) — el `meta.json` con SHA propio + imagen es lo que hace auditable *qué código produjo qué evidencia*.

Entrada nueva en `entrypoint.sh`: `gate-f1` → `python3 -m mutap_java.gate_f1`. Los unit tests (parser con XMLs enlatados, timeout) corren con `python3 -m mutap_java.tests` sin contenedor ni Maven.

---

## 8. Riesgos específicos de F1

| # | Riesgo | Mitigación |
|---|---|---|
| RF1-1 | La versión default de Surefire (super-pom de Maven 3.9) emite atributos distintos a los esperados | El parser es tolerante a atributos ausentes; la compuerta corre sobre el XML real del sujeto, no sobre supuestos; el XML real se congela como fixture de unit test |
| RF1-2 | `-Dtest` con Surefire antiguo falla el build si no casa ningún test | El nombre de clase es determinista y generado por nosotros; si ocurre, es `infra_error`, visible en el log |
| RF1-3 | JUnit 4.12: mensajes de `assertEquals(boolean,boolean)` via autoboxing podrían formatearse distinto | La sonda `probe_assert_values` lo verifica empíricamente en la compuerta; si el formato difiere, se ajusta la regex y el fixture congelado documenta el formato real |
| RF1-4 | El primer `mvn test -Dtest=…` offline necesita algún artefacto no cacheado en F0 | Flag `--online` de fallback en `maven.py`; el warm-up de F0 ya pobló compile+test para el ciclo completo, riesgo bajo |
| RF1-5 | Rutas: `getcwd()` implícito en algún subproceso | Prohibido `os.chdir` en todo `mutap_java/` (se pasa `cwd=` a subprocess) — regla de lint del proyecto desde F1 |

---

## 9. Orden de implementación propuesto

1. `model.py` + `surefire.py` con unit tests sobre XMLs sintéticos mínimos (rojo→verde sin Maven).
2. `sandbox.py` (absorbe la lógica de `bootstrap.sh` en forma programática; `bootstrap.sh` queda como gate F0 independiente).
3. `subject.py` (entrada `isNumber` + re-base I4).
4. `shell.py` (+ unit test de render del shell).
5. `maven.py` (+ unit test de timeout con `sleep`).
6. `gate_f1.py` — primera corrida real en contenedor; congelar el XML real como fixture; iterar hasta pasar la tabla §6.
7. Actualizar este documento con la sección de ejecución (patrón F0 §8), commit **sin coautoría**.

---

## 10. Detalles de implementación — qué se ejecutó realmente

Las secciones 1-9 son el plan; esta narra la ejecución (2026-07-21/22), incluyendo dos obstáculos no previstos y su resolución. Sigue el mismo patrón que [FASE_0_ENTORNO.md](FASE_0_ENTORNO.md) §8.

### 10.1 Módulos construidos, en el orden del §9

Los siete módulos se escribieron y verificaron en el orden propuesto: `model.py` → `surefire.py` (con fixtures XML sintéticas escritas a mano, imitando el formato real de Surefire) → `sandbox.py` → `subject.py` → `shell.py` → `maven.py` → `gate_f1.py`. Cada módulo de lógica pura tiene su prueba unitaria standalone (`mutap_java/tests/test_*.py`, estilo heredado de F0: sin pytest, `main()` con lista de chequeos impresos, `sys.path.insert` al repo raíz) agregada por `run_unit.py`. Las cuatro suites host-only (`model`, `surefire`, `shell`, `maven` — esta última probando el timeout con `sleep`, no con Maven real) corren **sin contenedor y sin red**: 42 chequeos en verde antes de tocar Maven por primera vez, validando la decisión "rojo→verde barato primero" del plan.

`subject.py` resolvió la inquietud I4 de una forma más simple que la prevista: en vez de reescribir las rutas absolutas `/Users/zhi/...` de RepoData, deriva la ubicación de la clase focal y del test inyectado **de la convención estándar de Maven** (`src/main|test/java/<paquete>/<Clase>.java`), que es estable entre máquinas y es justo lo que `shell.py`/`maven.py` necesitan — las rutas de RepoData nunca se leen para localizar archivos, solo para extraer paquete/versión de JUnit/imports.

### 10.2 Dos obstáculos reales, ninguno previsto exactamente así en el plan

**Obstáculo 1 — `junit-jupiter-api` desvía la detección de proveedor de Surefire.** La primera corrida de la compuerta compiló bien pero `mvn test` falló: `Cannot access central ... surefire-junit-platform:3.2.5`. El pom de Zappos declara `junit:junit:4.12` **y** `org.junit.jupiter:junit-jupiter-api:5.9.0` como dependencias de test (esta última no se había mirado en el análisis previo). Surefire auto-detecta el proveedor por lo que encuentra en el classpath de test, y con Jupiter presente eligió el proveedor de JUnit Platform (JUnit 5) — aunque nuestro shell solo usa anotaciones JUnit4 — y ese proveedor no estaba cacheado. Es la misma familia de problema que el EvoSuite de F0: una dependencia declarada que nuestro diseño no usa, bloqueando la resolución offline. Resuelto generalizando `docker/strip_evosuite.py` para quitar también cualquier artefacto `junit-jupiter*` de la copia sandbox del pom (documentado en el propio script).

**Obstáculo 2 — el proveedor JUnit4 tampoco estaba cacheado.** Tras el fix anterior, Surefire sí eligió `JUnit4Provider` (correcto), pero **ese** jar (`surefire-junit4:3.2.5`) tampoco estaba en `m2-cache`: el warm-up de F0 corrió `mvn test` sobre el sujeto **prístino, sin ningún test presente**, así que Surefire nunca tuvo que resolver ningún proveedor concreto — la compuerta F1 fue la primera ejecución que de verdad compiló y corrió un test JUnit4. Esto es exactamente el riesgo **RF1-4** anticipado en el plan (§8). Resuelto con el fallback que el plan proponía: `maven.py::_run_mvn` detecta los marcadores de "bloqueado en modo offline" (`"in offline mode"`, `"Cannot access central"`) y, solo en ese caso, reintenta **una vez sin `-o`**. Como `m2-cache` es un volumen con nombre, el artefacto queda cacheado para siempre — verificado corriendo la compuerta dos veces seguidas: la primera activó el fallback online, la segunda fue 100% offline y también pasó.

Ninguno de los dos era "el mismo obstáculo de F0 repetido": F0 encontró que un artefacto **no existe en absoluto** en Central (EvoSuite); F1 encontró que dos artefactos **sí existen** pero nunca se habían necesitado hasta que corrió un test real, que es un modo de fallo estructuralmente distinto y confirma por qué RF1-4 estaba en el plan como riesgo separado.

### 10.3 Resultado de la compuerta

```
GATE-F1 PASS (10/10 checks)
```

Las 10 verificaciones de la tabla §6 pasaron contra el sujeto real (`Strings.isNumber`, Zappos) dentro del contenedor: compilación de las 4 sondas, veredictos `PASS`/`ASSERT_FAIL` (con y sin `expected`/`actual`)/`RUNTIME_ERROR` exactamente como predijo el diseño, `error_line` presente en las tres sondas no-`PASS`, y el escenario de sintaxis rota devolviendo `compiled=False` sin excepción Python ni contaminar `infra_error`. El reporte XML real de Surefire se persiste ahora en `out/<run>/<escenario>/` (se añadió esa copia a `maven.py`, útil desde ya para F2+) y una copia se congeló como fixture de regresión en `mutap_java/tests/fixtures/surefire/real_isnumber_4probes.xml`, con su propio bloque de aserciones en `test_surefire.py` — así el parser queda protegido contra cambios futuros de formato de un upgrade de Surefire/JDK, no solo contra mis XMLs sintéticos escritos a mano.

Confirmación de aislamiento (repetida tras varias corridas): el `pom.xml` de Zappos en el host sigue con sus 2 menciones de `evosuite` y 2 de `jupiter` intactas, `src/test/java/com/zappos/json/util/` **no existe** en el host (nunca se creó fuera del sandbox efímero), y no quedó ningún `work/` residual.

### 10.4 Ficheros nuevos de esta fase

```
mutap_java/
  model.py · surefire.py · sandbox.py · subject.py · shell.py · maven.py · gate_f1.py
  tests/
    test_model.py · test_surefire.py · test_shell.py · test_maven_timeout.py · run_unit.py
    fixtures/surefire/
      synthetic_4probes.xml · synthetic_comparison_failure.xml · synthetic_skipped.xml
      real_isnumber_4probes.xml     ← congelado de una corrida real (§10.3)
docker/
  strip_evosuite.py    (generalizado: también quita junit-jupiter)
  entrypoint.sh         (+ comandos `unit` y `gate-f1`)
```

---

*F1 planificada el 2026-07-21 sobre datos verificados del sujeto (JUnit 4.12, paquete y ruta de `Strings.java`, entrada RepoData de `isNumber`) y las decisiones cerradas de F0. Implementada y verificada el 2026-07-22: compuerta `GATE-F1 PASS (10/10)` contra el sujeto real, dentro del contenedor, con host intacto.*
