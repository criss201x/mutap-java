# Registro de decisión: modelo LLM para la corrida de verificación

**Estado:** **aceptado y cableado.** El usuario confirmó `qwen2.5-coder:14b` como primario el 2026-07-24 ("he probado el 14b localmente y funciona bien"), con la salvedad de que falta probarlo con el razonamiento que exige el experimento (eso ocurre en la corrida real, §5). La conectividad contra Ollama quedó implementada y verificada (§4.1): `LLM-CHECK OK` en 4.7s contra el 14B real.
**Fecha:** 2026-07-24.
**Contexto:** cierre de F4 ([FASE_4_BUCLE.md](../FASE_4_BUCLE.md) §11.7, decisión D4.1). La maquinaria del bucle está verificada con un doble determinista; faltaba elegir el modelo real para la corrida de verificación. Todos los candidatos son modelos locales (tags de Ollama), lo que confirma el camino de endpoint local previsto desde F0 (servicio `llm` en el compose + red `mutap-net`).

Esta decisión debe quedar **fundamentada y justificada en la documentación** (requisito explícito del usuario); este archivo es ese registro.

---

## 1. Criterios (derivados de la documentación del proyecto)

| # | Criterio | Origen |
|---|---|---|
| **C1** | La tarea es generar **métodos de test JUnit en Java** → tarea de *código*, no de lenguaje general | Objetivo del proyecto; arnés F1-F4 |
| **C2** | Objetivo = **verificación cualitativa** de los 3 patrones (behavior repair; inyección de supervivientes; fortalecimiento por rondas). **No** se maximiza el MS ni se replican los números de MuTAP | [README](../README.md), [PLAN_MIGRACION](../PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) |
| **C3** | Los tests generados deben **compilar**. ChatTester documentó que un LLM general produce solo **~24.8%** de tests ejecutables; un especialista de código reduce la carga de compile-repair y mantiene limpia la verificación | [INFORME_ARQUITECTURA_CHATTESTER](INFORME_ARQUITECTURA_CHATTESTER.md) §1 |
| **C4** | El bucle corre **local** con muchas llamadas (inicial + 1 por mutante superviviente + reintentos de compile-repair) × ≥3 repeticiones × 1-2 sujetos → velocidad e impronta de memoria importan | [FASE_4_BUCLE.md](../FASE_4_BUCLE.md) §5.2 |
| **C5** | Reproducibilidad con `temperature=0` (soportado localmente por todos vía Ollama) | PLAN_MIGRACION §11 |
| **C6** | Precedente de las fuentes: MuTAP usó **Codex** (modelo de código) + llama-2-chat; ChatTester usó gpt-3.5-turbo, **CodeLlama-Instruct-34B** y **CodeFuse-CodeLlama-34B** (ambos de código). La familia de código es el precedente establecido | ambos informes |

**Consecuencia de C2 (clave):** como el objetivo es *demostrar el patrón*, no *maximizar el MS*, no se necesita el modelo más potente. Se necesita uno **competente y estable**: suficientemente bueno para (a) producir JUnit compilable de forma fiable (si no, el compile-repair se dispara constantemente y enturbia la verificación) y (b) razonar, al menos a veces, un input que mate a un mutante superviviente (para que el patrón 3 se manifieste con un modelo real). Capacidad por encima de ese umbral es coste sin retorno de validez.

---

## 2. Evaluación de los candidatos

### 2.1 Descartes por categoría

| Candidato | Veredicto | Razón |
|---|---|---|
| `llama3.2-vision:11b` | **Descartado** | Multimodal (visión). No hay imágenes en la tarea → *error de categoría*; el tuning de visión no aporta y puede restar en código puro. Contradice C1. |
| `llama3.2:3b` | Descartado como primario | Propósito general y muy pequeño. Riesgo alto de tests no compilables (C3) y salida ruidosa que enturbia la demostración (C2). |
| `llama3.1:8b` | Descartado como primario | Propósito general competente, pero por C1/C3/C6 un especialista de código de 7B lo supera en esta tarea concreta. |
| `gemma4:12b` (prob. `gemma3:12b`) | Descartado como primario | Propósito general (multimodal). Mismo argumento que llama3.1:8b: a 12B sigue siendo peor ajuste que un especialista de código más pequeño para *generar Java compilable*. |
| `deepseek-coder:6.7b` | Descartado como primario | Especialista de código, pero de generación anterior (DeepSeek-Coder V1, 2023); superado por DeepSeek-Coder-V2 y por Qwen2.5-Coder. |

### 2.2 Finalistas (especialistas de código actuales)

| Candidato | Perfil | Ajuste al experimento |
|---|---|---|
| `qwen2.5-coder:7b` | Especialista de código de generación actual; fuerte para su tamaño; **rápido** | Fallback pragmático; muy probablemente suficiente para la dificultad real de estos sujetos |
| **`qwen2.5-coder:14b`** | Especialista actual; **punto óptimo capacidad/practicidad** | **Elegido** (§3) |
| `deepseek-coder-v2:16b` | Especialista MoE (~2.4B parámetros activos de 16B) → rápido pese al tamaño | Alternativa fuerte por velocidad; buen candidato para el 2º modelo de corroboración |
| `qwen2.5-coder:32b` | El más capaz de la lista | Descartado como primario: lento localmente en un bucle (C4), y C2 no exige el máximo de capacidad |

---

## 3. Decisión

**Modelo primario: `qwen2.5-coder:14b`.**

Justificación: es el mejor equilibrio entre las dos propiedades que el experimento sí necesita (compilabilidad fiable por C1/C3 + capacidad de razonar inputs que maten mutantes) y la practicidad de un bucle local repetido (C4). Es especialista de código de generación actual (C6), y su escalera de tamaños (7/14/32B) permite elegir con precisión el punto capacidad/velocidad.

**Por qué NO el más grande (`qwen2.5-coder:32b`):** por C2 (objetivo cualitativo) y C4 (coste del bucle local con muchas llamadas ×3 repeticiones); su capacidad extra compra tiempo de cómputo, no validez.

**Fallback si el 14B resulta lento en esta máquina: `qwen2.5-coder:7b`.** Para la dificultad real de los sujetos (los inputs que matan a los 4 mutantes matables de `isNumber` son strings simples: `".5"`, `"+123"`, `"1-2"`, `"1a2"` — ver FASE_4 §3) es muy probablemente suficiente, y la observación del usuario de que algunos modelos corren más rápido en esta máquina lo hace atractivo.

**Corroboración opcional (robustez metodológica): un segundo modelo distinto**, preferentemente `deepseek-coder-v2:16b` (arquitectura y familia distintas, rápido por ser MoE). Correr el experimento con dos modelos replicaría directamente el hallazgo de ambas fuentes de que la técnica **generaliza entre LLMs**, lo que fortalece la afirmación cualitativa sin coste conceptual (la fachada `Unit`/`make_llm` hace el cambio trivial).

---

## 4. Conectividad: diseño implementado (2026-07-24)

El usuario ya tenía Ollama corriendo nativo en el host (con `OLLAMA_MODELS` apuntando a `/run/media/cristian/cristian/ollama_models`, 64GB, donde ya había validado el 14B) y pidió una configuración reproducible — proponiendo como ejemplo containerizar Ollama con la ruta de modelos como variable de entorno. Antes de implementar se verificaron tres hechos del host que determinaron el diseño final:

| Hallazgo verificado | Consecuencia |
|---|---|
| GPU NVIDIA RTX 5060 (8GB) presente, pero Docker **sin** `nvidia-container-toolkit` (`Default Runtime: runc`, sin runtime `nvidia`) | Un Ollama *dentro* de un contenedor correría solo en CPU — mucho más lento que el 14B ya validado en el host |
| Un proceso `ollama serve` nativo ya corriendo (PID confirmado), sirviendo el store de 64GB ya poblado | Containerizar Ollama duplicaría el servicio sin ninguna ganancia, y además más lento (sin GPU) |
| Ese Ollama nativo escucha en `127.0.0.1:11434` (verificado con `ss`), mientras el gateway del bridge de Docker es `172.17.0.1` — **interfaces distintas** | Un contenedor en una red bridge normal (`mutap-net`) recibiría conexión rechazada; hace falta una vía al loopback del host |

### 4.1 Opción A (activa por defecto): `network_mode: host` en el contenedor `runner`

Dentro de `docker-compose.yml`, el servicio `runner` usa `network_mode: host` (Linux-only, coherente con el alcance del proyecto): así `localhost:11434` **dentro** del contenedor es literalmente el loopback del host, y reutiliza el Ollama nativo con GPU **sin ningún cambio** en la instalación ya validada por el usuario — cero reconfiguración de Ollama, cero re-descarga del store de 64GB.

Configuración por entorno, en `docker/.env` (gitignored; plantilla en `docker/.env.example`):
```
LLM_PROVIDER=local
LLM_MODEL=qwen2.5-coder:14b
LLM_BASE_URL=http://localhost:11434
LLM_TEMPERATURE=0
```

**Verificado:** `docker compose run --rm runner llm-check` → `LLM-CHECK OK (4.7s)`, respuesta real del 14B a través de la red del host. Las 9 suites de `unit` (117 chequeos) y `gate-f1` siguieron en verde con `network_mode: host` activo — no-regresión confirmada.

### 4.2 Opción B (documentada, no activa): Ollama containerizado

Se dejó completa (no solo el stub comentado desde F0) en `docker-compose.yml`, para una máquina sin GPU/Ollama nativo: servicio `llm` con imagen `ollama/ollama`, `OLLAMA_MODELS=/models` como variable de entorno apuntando al bind-mount `${OLLAMA_MODELS_HOST_PATH}:/models` — exactamente el patrón "ruta de modelos como variable de entorno" que propuso el usuario. Incluye el bloque de passthrough GPU comentado (`deploy.resources.reservations.devices`, requiere `nvidia-container-toolkit`) para quien sí tenga esa pieza configurada. Se activa comentando/descomentando el bloque correspondiente y ajustando `LLM_BASE_URL=http://llm:11434`.

### 4.3 El adaptador (`llm.py::OllamaLLM`)

Cliente HTTP contra `POST /api/chat` de Ollama usando solo `urllib` de stdlib (una llamada JSON no justifica una dependencia nueva). `make_llm()` resuelve `provider=local` a `OllamaLLM(base_url, model, temperature)` — el modelo es un string resuelto en tiempo de request, así que cambiar de `qwen2.5-coder:14b` a `:7b` o a otra familia **nunca toca este código**, solo la variable de entorno `LLM_MODEL` — la propiedad de "cambio de modelo fácil" que pidió el usuario queda satisfecha por diseño, no por promesa.

### 4.4 Verificación de conectividad, separada de las compuertas deterministas

`llm_check.py` (comando `llm-check`) hace una llamada real de una palabra ("responde PONG") para verificar la conexión **antes** de lanzar la corrida completa. Deliberadamente **no** forma parte de `unit` ni de `gate-f1..f4`: esas compuertas deben seguir siendo herméticas y sin red (usan `FixtureLLM`/`ScriptedLLM`), y mezclar una llamada real de red las volvería no deterministas y dependientes de que Ollama esté corriendo.

### 4.5 Bug encontrado y corregido durante la verificación

Al probar la conectividad se descubrió que `docker/entrypoint.sh` tenía `bash|sh) exec bash ;;`, que **ignora** cualquier argumento extra — `docker compose run --rm runner bash -c '...'` lanzaba un bash vacío sin ejecutar el comando, en vez de fallar visiblemente. Se corrigió eliminando ese caso especial (el catch-all `*) exec "$@"` ya maneja `bash`/`bash -c '...'`/`sh` correctamente sin necesidad de un caso dedicado). Verificado: `bash -c 'echo $LLM_MODEL'` ahora imprime el valor esperado.

### 4.6 Próximos pasos hacia la corrida de verificación

- Cada corrida debe registrar `provider`/`model`/`params`/fecha en `meta.json` (reproducibilidad de *hallazgos*, no de *números* — coherente con C2).
- Repetir ≥3 veces por sujeto (práctica de las fuentes) antes de sacar conclusiones cualitativas.
- El usuario señaló que falta validar el 14B específicamente con el tipo de razonamiento que exige este experimento (identificar inputs que maten mutantes concretos) — eso es precisamente lo que medirá la primera corrida real del bucle de F4.

### 4.7 Logging de llamadas al LLM y punto de entrada de la corrida real (implementado)

`LoggingLLM` (`llm.py`) envuelve de forma transparente cualquier `LLM` y registra cada llamada — `system`, `prompt`, `response`, `elapsed_seconds`, `error` — a `out_dir/llm_calls.jsonl`, sin que `orchestrator.py` sepa que está pasando. Cubre los 3 sitios donde el bucle llama al modelo (prompt inicial, prompt aumentado, reintentos de compile-repair), incluyendo el tercero, que antes no se persistía en ningún archivo.

`run_experiment.py` (comando `run-f4-real`) es el punto de entrada de la corrida científica real: usa `make_llm()` (el proveedor de `docker/.env`) en vez del `ScriptedLLM` de `gate_f4.py`, y **no afirma una tabla fija de pass/fail** — reporta resultados y compara el MS final contra el techo razonado en FASE_4_BUCLE.md §3 (24/27 para `isNumber`), sin exigirlo. Ver [README.md](../README.md) sección "The real experiment run" para los pasos exactos.

---

*Decisión tomada aplicando los criterios documentados del proyecto (C1-C6) a los candidatos disponibles localmente, y confirmada por el usuario el 2026-07-24. Conectividad diseñada a partir de hechos verificados del host (GPU sin passthrough a Docker, Ollama nativo en 127.0.0.1) e implementada como `network_mode: host`, con la alternativa containerizada documentada para otras máquinas. Verificado end-to-end: `LLM-CHECK OK` contra el modelo real.*
