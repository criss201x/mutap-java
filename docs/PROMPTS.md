# Plantillas de prompt y reglas de fusión

Este documento reproduce **literalmente** todo el texto que el arnés envía al
modelo en las tres condiciones. Las plantillas se generan desde el código, y el
código es la fuente de verdad. Aquí aparecen solo para leerlas sin ejecutar nada.
Los marcadores `{entre_llaves}` son los huecos que el arnés rellena. En el código
son argumentos de función. Los nombres en español son solo de este documento.

Todas las llamadas usan la API `/api/chat` de Ollama con un mensaje de sistema y
un mensaje de usuario, `stream: false` y `options: {"temperature": 0}`. Ninguna
otra opción de muestreo se fija. En particular, el cliente no envía `num_ctx`
([mutap_java/llm.py](../mutap_java/llm.py), `OllamaLLM._chat`). La única
diferencia entre llamadas es que el crítico de C añade `format` con el esquema
JSON de la sección 4 (decodificación restringida).

## 0. Huellas de los archivos

Las plantillas no cambiaron durante ninguna de las dos rejillas. Los hashes de
los tres archivos son idénticos en `0b2ccb5`, el commit con el que arrancó la
rejilla de qwen; en `6c64591`, la corrección con la que se repitieron las 18
corridas interrumpidas; en `4a394cc`, el arranque del brazo con DeepSeek; y en
`HEAD`.

| Archivo | SHA-256 | Último cambio |
|---|---|---|
| [mutap_java/critic_prompt_v1.txt](../mutap_java/critic_prompt_v1.txt) | `7065e2041680a0e9e9227ecd0e5e55955c7c16d33a0dbe0c1b7c8d4ca22849bf` | `a1de678` (2026-07-27) |
| [mutap_java/prompts.py](../mutap_java/prompts.py) (`initial_prompt`, `augmented_prompt`) | `00efc3969874aed9e3f9e5e6746da8c4f5d73d0b2aff3c9e8f8d33a3cf77cb41` | `b8c0c53` (2026-07-24) |
| [mutap_java/critic_agent.py](../mutap_java/critic_agent.py) | `c977b86bb4bd7eefff72bcfcaa19fab823be4108379dd2748d6f4f5dd732ce7e` | `a1de678` (2026-07-27) |

El hash de `critic_prompt_v1.txt` se calcula sobre los bytes del archivo, y el
arnés lo registra en cada corrida de C (`meta.json`, campo
`critic_prompt_sha256`). Las 57 corridas de C publicadas en
[datos/](../datos/) llevan el valor de la tabla: 36 de qwen y 21 de DeepSeek,
contando también los intentos reemplazados. Para comprobarlo:

```bash
sha256sum mutap_java/critic_prompt_v1.txt
grep -rh critic_prompt_sha256 datos/*/corridas/c-real --include=meta.json | sort | uniq -c
```

El texto exacto que recibió el modelo en cada ronda también está publicado. Se
encuentra en `round_*/prompt.txt` (generación de A y B), en
`round_*/critic_prompt.txt` (crítico de C) y en `llm_calls.jsonl` (todas las
llamadas, incluida la reparación de compilación), dentro de
`datos/<modelo>/corridas/`.

## 1. Mensajes de sistema

| Uso | Mensaje de sistema |
|---|---|
| Generación inicial (A, B, C) y aumentación (B) | `You are a professional who writes Java JUnit 4 test methods.` |
| Reparación de compilación (A, B, C) | `You are a professional who repairs a Java JUnit 4 test method so it compiles.` |
| Crítico semántico (C) | `You are a meticulous reviewer of unit-test assertions. You reason about what a method is supposed to do and whether its assertions are sufficient.` |

## 2. Núcleo común: generación inicial (`initial_prompt`)

Es el mismo para A, B y C y produce la ronda 0 de las tres condiciones. Como el
prompt es idéntico byte a byte, la respuesta a temperatura cero suele coincidir
entre condiciones, pero no siempre. El artículo trata ese no determinismo
residual en §3.3.

````text
# Class under test
package {paquete};
public class {Clase} {
    // ... other members omitted ...
}

# Focal method
{cuerpo_del_metodo_focal}

# Instruction
Write a JUnit 4 test method for `{sentencia}`. Use only JUnit 4 assertions (assertTrue/assertFalse/assertEquals). Return only the test method body (a single @Test method), enclosed in ``` ```.
````

`{sentencia}` es la firma del método focal tal como figura en
[datos/sujetos_f7.csv](../datos/sujetos_f7.csv), columna `sentencia`.
`{cuerpo_del_metodo_focal}` es su código fuente, con el Javadoc incluido.

## 3. Núcleo común: reparación de compilación (`repair_prompt`)

Se usa en las tres condiciones cuando un candidato no compila. Su presupuesto es
de 2 intentos por candidato (`MUTAP_COMPILE_BUDGET`, por defecto `2`).

````text
# Test method
{metodo_test_candidato}

# Compiler error
{error_del_compilador}

# Instruction
Repair the test method so it compiles. If a type cannot be found, add the `import` statements it needs before the method. Return the imports and the single @Test method only, enclosed in ``` ```. Do NOT include a package statement or a class declaration.
````

## 4. Condición B: prompt aumentado con un mutante superviviente (`augmented_prompt`)

En cada ronda i ≥ 1, B elige un mutante superviviente **de `M_señal`** que aún no
haya usado, y le muestra al modelo el método focal mutado. Los mutantes de
`M_eval` nunca entran en este prompt.

````text
# Class under test
package {paquete};
public class {Clase} {
    // ... other members omitted ...
}

# Focal method
{cuerpo_del_metodo_focal}

# Current test method
{metodos_test_actuales}

# Instruction
The previous test method cannot detect the change in the following code snippet (a mutated version of the focal method):
```java
{metodo_focal_mutado}
```
Generate a NEW JUnit 4 test method that detects the fault: it must fail on the mutated version and pass on the original focal method. Use only JUnit 4 assertions (assertTrue/assertFalse/assertEquals). Return only the test method body (a single @Test method), enclosed in ``` ```.
````

`{metodos_test_actuales}` contiene los métodos `@Test` de la suite en su estado
actual, unidos por una línea en blanco. `{metodo_focal_mutado}` es el campo
`mutated_method_src` del mutante en `datos/mutantes/<Sujeto>.json`.

## 5. Condición C: agente crítico semántico

### 5.1 Plantilla `critic_prompt_v1.txt` (literal)

````text
# Method under test
{focal_method_signature}

{focal_method_source}

# Current test assertions
{current_assertions}

# Instruction
You are reviewing the test assertions above for SUFFICIENCY, by reasoning about
what the method under test is supposed to do. Judge the assertions on exactly
three dimensions:

1. postcondition -- What observable effects does this method promise, judging
   from its signature, its name, its documentation if any, and its code? Which
   of those promised effects is no current assertion checking at all?

2. edge_case -- Given the types and domain of the inputs, which boundaries are
   not exercised by any current assertion? Consider null, empty, minimum and
   maximum values, and the branch transitions visible in the method body.

3. discriminative_strength -- Is any current assertion too weak to tell correct
   behaviour apart from incorrect behaviour? An assertion that only checks that
   a result is non-null, when the method promises a specific value, is an
   example of a weak assertion.

For every gap you find, propose ONE new JUnit 4 assertion that closes it. Write
each assertion as a single Java statement, using only assertTrue, assertFalse or
assertEquals, and calling the method under test by its class and method name
exactly as the existing assertions do. Reason only from the source code and the
assertions shown above. Do not propose an assertion that duplicates one that is
already present.

Answer with JSON matching the required schema. If the current assertions are
already sufficient on all three dimensions, answer with an empty assessment
list.
````

Los marcadores se sustituyen por reemplazo literal de texto, no con
`str.format`. Así, una llave que aparezca en el código Java no rompe la plantilla.

### 5.2 Esquema JSON de salida (parámetro `format` de Ollama)

```json
{
  "type": "object",
  "properties": {
    "assessment": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "dimension": {"type": "string",
                        "enum": ["postcondition", "edge_case", "discriminative_strength"]},
          "issue": {"type": "string"},
          "new_or_revised_assertion": {"type": "string"}
        },
        "required": ["dimension", "issue", "new_or_revised_assertion"]
      }
    }
  },
  "required": ["assessment"]
}
```

### 5.3 Qué ve el crítico, y cómo se garantiza

[critic_agent.py](../mutap_java/critic_agent.py) construye el prompt del crítico
con una sola función, cuya firma admite exactamente tres cadenas:

```python
def build_critic_context(focal_method_source: str,
                         focal_method_signature: str,
                         current_assertions: str) -> str
```

- `focal_method_source` es el código fuente del método focal, con el Javadoc.
- `focal_method_signature` es su firma (la misma `sentencia`).
- `current_assertions` es el texto de los métodos `@Test` de la suite actual,
  tal como están escritos en el archivo
  (`critic_loop.current_assertions_text`). Incluye los literales que dejó la
  reparación de comportamiento, porque forman parte del estado de la suite. No
  incluye su procedencia: ni qué acción de reparación los produjo, ni los valores
  observados en ejecución.

El crítico nunca ve mutantes, veredictos, puntuaciones, errores del compilador,
salidas de Surefire ni la partición. Esto no depende de la redacción del prompt.
Lo impone la estructura del código: `critic_agent.py` no importa ningún módulo
del arnés, y
[mutap_java/tests/test_critic_agent.py](../mutap_java/tests/test_critic_agent.py)
lo comprueba sobre el árbol sintáctico. Si el módulo importa `mutation`,
`mutation_score`, `surefire`, `maven`, `sandbox`, `behavior_repair`,
`measure_suite`, `orchestrator` o `partition`, la prueba falla. La misma
comprobación se aplica a `critic_loop.py` frente a los módulos de medición. Para
ejecutarla:

```bash
docker compose -f docker/docker-compose.yml run --rm runner unit
```

## 6. Reglas de fusión: qué entra en la suite

En las tres condiciones, la suite **solo crece**. Una ronda añade métodos y
nunca edita ni borra los que ya están (D6.5).

| | Unidad que produce cada ronda | ¿Métodos `@Test` nuevos? |
|---|---|---|
| **A** | Una sola pasada. Los métodos `@Test` de la respuesta se conservan **separados** y con nombres únicos (`normalize_to_methods`). Así, el filtro del invariante puede descartar un método sin arrastrar a los demás. | Sí, todos los de la única respuesta |
| **B** | Si la respuesta trae varios métodos, se funden en **un único** `@Test` por ronda (`normalize_to_single_method` y `extract_candidate`). Ese método pasa por la reparación de compilación y la de comportamiento, y se **añade** a la suite. | Uno por ronda, añadido |
| **C** | El crítico no escribe métodos, sino sentencias de aserción. `_usable_assertion` descarta cualquier propuesta que contenga `@Test` o que no contenga `assert`. Las propuestas aceptadas se envuelven en **un único** `@Test` nuevo (`wrap_as_test_method`), que recorre el mismo núcleo que B y se **añade** a la suite. | Uno por ronda, construido por el arnés |

Paradas: `r_max = 10` rondas en B y en C. B se detiene además con
`NO_UNUSED_SURVIVORS` (no le quedan supervivientes de `M_señal` sin usar),
`MS_100` o `NOTHING_MEASURABLE` (todo el conjunto señal resulta problemático). C
se detiene con `CRITIC_NO_PROPOSALS` (evaluación vacía),
`CRITIC_ONLY_DUPLICATES` (solo propone aserciones que ya están, lo análogo a la
regla de no reutilizar de B), `CRITIC_FIXPOINT` (hubo propuestas, pero ninguna
sobrevivió al núcleo), `CRITIC_REDUNDANT_AFTER_REPAIR` (lo que sobrevivió quedó,
tras la reparación, idéntico a algo que ya estaba en la suite) o
`CRITIC_PARSE_ERROR`. El motivo de parada de cada celda está en la columna
`parada` de `datos/<modelo>/celdas.csv`.
