# Datos del experimento

Esta carpeta contiene los datos de entrada y salida de todas las corridas del
estudio: la rejilla principal con `qwen2.5-coder:14b` y el brazo de
generalización con `deepseek-coder-v2:16b`. Para recalcular las tablas del
artículo basta con esta carpeta. No hacen falta Docker, el modelo ni los
proyectos sujeto:

```bash
pip install numpy scipy          # verificado con numpy 2.5.5 y scipy 1.18.1
python3 datos/reproducir_tablas.py
```

La salida de [reproducir_tablas.py](reproducir_tablas.py) sigue el orden del
artículo: Tabla 4, Tabla 5 con su análisis de sensibilidad, los contrastes de
§3.1.3 (Friedman, Wilcoxon con corrección de Holm, Â12 de Vargha-Delaney y el IC
bootstrap con semilla 2026 y 10 000 réplicas), la Tabla 6 con los tres criterios
de agregación, la tasa de intervención del crítico y la Tabla 7 con el contraste
de H0-4.

## Contenido

| Ruta | Contenido |
|---|---|
| [sujetos_f7.csv](sujetos_f7.csv) | Los 15 métodos de Apache Commons: proyecto, etiqueta y commit de git, clase, método, firma, recuento de mutantes y tamaño de cada mitad |
| [particion_f7.csv](particion_f7.csv) | Los 371 mutantes, con el operador, la línea, el cambio y la mitad (`M_senal` / `M_eval`) a la que pertenece cada uno, con semilla 20260728 |
| [mutantes/](mutantes/) | Un JSON por sujeto con el conjunto congelado de mutantes, incluido el código del método mutado y la partición |
| `<modelo>/celdas.csv` | Una fila por celda planificada: 135 para qwen y 45 para DeepSeek |
| `<modelo>/ms_por_sujeto.csv` | Puntuación de mutación por sujeto y condición. En qwen es la **Tabla 5** |
| `<modelo>/meval_por_mutante.csv` | Veredicto de cada mutante de `M_eval` en cada corrida medida |
| `<modelo>/invariante_regresion.csv` | Resultado del filtro del invariante de regresión en cada corrida completada |
| `<modelo>/intentos_reemplazados.csv` | Corridas interrumpidas en intentos anteriores y repetidas después |
| `<modelo>/ledger/` | Los ledgers originales de la rejilla, sin modificar: el definitivo y los de intentos anteriores |
| `<modelo>/corridas/` | Los artefactos de texto de cada corrida: prompts, respuestas, llamadas al modelo, suites, mediciones y XML de Surefire |
| [exportar.py](exportar.py) | Genera todo lo anterior a partir de `out/` |
| [reproducir_tablas.py](reproducir_tablas.py) | Recalcula las tablas y los contrastes a partir de los CSV |

`<modelo>` es `qwen2.5-coder_14b` o `deepseek-coder-v2_16b`.

## Procedencia y reglas de selección

- **El ledger es la fuente de verdad.** Cada celda del ledger definitivo
  (`<modelo>/ledger/f7_grid_ledger*.json`) se asocia a su directorio de corrida
  mediante la ruta que el propio ledger registra en su campo `tail`. No se
  seleccionan corridas buscando `meta.json` en `out/`, porque algunos sujetos
  conservan corridas ajenas a la rejilla (pruebas de extremo a extremo y pilotos)
  con el mismo modelo y la misma semilla.
- **La partición es la misma en todas las corridas de un sujeto**, con los dos
  modelos. `exportar.py` lo comprueba sobre cada `signal_set.json` antes de
  escribir `mutantes/` y `particion_f7.csv`, y aborta si encuentra una
  discrepancia.
- **Solo se mide sobre `M_eval`.** `exportar.py` aborta si algún mutante medido
  queda fuera de `M_eval`.
- **Puntuación de mutación:** `ms = muertos / (muertos + supervivientes)`. Los
  mutantes *problemáticos* quedan fuera del denominador: la suite lanza una
  excepción ajena a la aserción, así que no se puede decidir si detecta el
  mutante. La identidad se comprobó en las 93 corridas de qwen que tienen
  `ms_meval`.

## Las 135 celdas de qwen y las 18 corridas repetidas

El artículo usa dos grupos de 18 que conviene no confundir.

1. **117 de 135 celdas completadas.** Las 18 que no completaron
   (`estado = fallida` en `celdas.csv`) son las 9 de B y las 9 de C de los tres
   sujetos de commons-codec que devuelven arreglos: `QuotedPrintableCodec`,
   `BinaryCodec` y `URLCodec`. En todas, la ronda inicial descarta cada aserción
   y el bucle se detiene con
   `round 0 produced no usable IUT (initial generation failed)`. No hay ninguna
   otra celda fallida.
2. **18 corridas interrumpidas y repetidas.** Están en
   `intentos_reemplazados.csv` (`intento = antes_de_corregir_reparacion_6c64591`)
   y su ledger es `ledger/f7_grid_ledger_before_repair.json`. Afectan a cuatro
   sujetos: `Fraction` C ×3, `Conversion` B ×3 y C ×3, `ExceptionUtils` B ×3 y
   C ×3, e `InheritanceUtils` B ×3. La reparación de comportamiento intentó
   reescribir aserciones cuyo valor esperado era una constante o la construcción
   de un objeto (`REWRITE unsupported for literal type: …`). Se corrigió en el
   commit `6c64591` para que esas aserciones se descarten y se repitieron las 18
   corridas completas. La columna `reemplazada_por` lleva al directorio de la
   repetición, que es el que figura en `celdas.csv`. Los directorios de las
   corridas interrumpidas también se publican, en `corridas/`.

## Diccionario de columnas

### `sujetos_f7.csv`

| Columna | Significado |
|---|---|
| `proyecto`, `etiqueta_git`, `commit` | Proyecto de Apache Commons y la revisión exacta que se usó |
| `paquete`, `clase`, `metodo`, `sentencia` | Identificación del método focal. `sentencia` es la firma que recibe el prompt |
| `mutantes_generados` | Salida bruta del mutador |
| `mutantes_tras_filtrado` | Lo que queda tras quitar los mutantes que no compilan y los duplicados. Es el conjunto congelado |
| `n_m_senal`, `n_m_eval` | Tamaño de cada mitad de la partición |
| `semilla_particion` | 20260728 |
| `ms_a_cribado`, `criterio_admision` | Puntuación de A en el cribado previo a la congelación y la razón por la que se admitió el sujeto |
| `medible_modelo_principal` | Si las tres condiciones tienen alguna medición con qwen. Son 12 de 15 |

### `particion_f7.csv`

`sujeto`, `mutante` (id), `operador` (ROR, LCR, COD o INC), `linea` (línea del
archivo fuente), `original` y `mutado` (el fragmento cambiado), `mitad` (`M_senal`
o `M_eval`) y `semilla`.

### `<modelo>/celdas.csv`

| Columna | Significado |
|---|---|
| `proyecto`, `sujeto`, `condicion`, `repeticion` | Identificación de la celda |
| `estado`, `rc` | `completada` (rc 0) o `fallida` |
| `minutos`, `finalizada_utc` | Tiempo transcurrido de la celda y hora en que terminó, según el ledger |
| `corrida` | Directorio de la corrida, relativo a `<modelo>/corridas/` |
| `error` | Última línea informativa del error, si la celda falló |
| `ms_meval` | Puntuación de mutación sobre `M_eval` después del filtro del invariante. Vacía si la suite no tiene ningún método válido, si no compiló o si la celda falló |
| `ms_sin_filtro` | Puntuación de la suite sin filtrar. Solo existe cuando el filtro descartó algún método. Es informativa y no se reporta como resultado |
| `suite_compilo` | Si la suite final compiló contra el método original |
| `metodos_validos`, `metodos_invalidos` | Métodos `@Test` que pasan o fallan contra el método original |
| `tasa_violacion_invariante` | `metodos_invalidos / total` |
| `meval_muertos`, `meval_supervivientes`, `meval_problematicos` | Recuento de veredictos sobre `M_eval` |
| `llamadas_modelo`, `tiempo_modelo_s` | Número de llamadas al modelo y suma de su tiempo de respuesta, según `llm_calls.jsonl` |
| `rondas` | Rondas hasta la parada. En A siempre es 1 |
| `construccion_comun` | Invocaciones de Maven compartidas por las tres condiciones, que son la comprobación de compilación de los mutantes brutos |
| `construccion_atrib` | Invocaciones de Maven atribuibles a la condición. Cada fase (`mvn-compile`, `mvn-test`) cuenta como una invocación |
| `construccion_atrib_solo_compile` | La parte de la columna anterior que corresponde a compilaciones |
| `parada` | Motivo de parada del bucle (ver [docs/PROMPTS.md](../docs/PROMPTS.md), §6) |
| `critico_rondas`, `critico_rondas_con_incorporacion` | Solo C: llamadas al crítico, y de ellas cuántas incorporaron al menos una aserción |
| `critico_propuestas`, `critico_aceptadas` | Solo C: aserciones que propuso el crítico y aserciones que sobrevivieron al núcleo |

### `<modelo>/ms_por_sujeto.csv`

| Columna | Significado |
|---|---|
| `ms_rep1` … `ms_rep3` | Valor de cada repetición según la regla del artículo (ver abajo). Vacío si la repetición no aporta medición |
| `repeticiones_completadas`, `repeticiones_medidas` | Cuántas terminaron y cuántas aportan un valor |
| `repeticiones_sin_oraculo_valido` | Repeticiones cuya suite compiló y se ejecutó pero violó el invariante en todos sus métodos. Cuentan como 0 |
| `repeticiones_suite_no_compilo` | Repeticiones excluidas porque la suite final no compiló |
| `media` | Media de las repeticiones medidas: **el valor de la Tabla 5** |
| `media_sensibilidad_solo_oraculo_valido` | Media usando solo las repeticiones con oráculo válido. Es el análisis de sensibilidad del artículo |
| `varia_entre_repeticiones` | Si las repeticiones medidas difieren entre sí |
| `sujeto_medible` | Si las tres condiciones tienen al menos una medición |
| Filas `MEDIA (n = …)` | Media sobre los sujetos medibles |

**Regla de la Tabla 5 (artículo, §3.1.2).** Una repetición cuya suite compiló y
se ejecutó, pero en la que todos los métodos fallan contra el método original,
cuenta como 0: es un resultado observado, la suite no tiene ningún oráculo
válido. Esto pasa en la repetición 1 de A con `ArrayUtils.insert`, que deja A
de ese sujeto en 0,222 y la media de A en 0,276. Una suite que no compiló no
aporta medición: es el caso de las repeticiones 1 y 2 de C con
`PatternOptionBuilder.parsePattern`, porque `assertThrows` no existe en JUnit
4.12, y por eso C de ese sujeto vale 0,625. En el análisis de sensibilidad, la
media de A con solo las repeticiones válidas es 0,4285, sobre 8 sujetos.

### `<modelo>/meval_por_mutante.csv`

`sujeto`, `condicion`, `repeticion`, `corrida`, `suite`, `mutante` y `veredicto`
(`KILLED`, `SURVIVED` o `PROBLEMATIC`). Cada fila es un mutante de `M_eval` en
una corrida que llegó a medir. La columna `suite` distingue dos casos:

- `filtrada`: la suite después del filtro del invariante. Es la que se puntúa
  (`ms_meval`) y la base de la Tabla 6.
- `sin_filtro`: la suite completa, antes de descartar los métodos que fallan
  contra el método original. El arnés solo la mide cuando el filtro descarta
  algún método, y solo por transparencia: sus veredictos nunca entran en una
  puntuación reportada. En la práctica solo ocurre en A, porque en B y C la
  reparación de comportamiento deja válidos todos los métodos. En las corridas
  en que el filtro no deja ningún método válido, estas son las únicas filas.

### `<modelo>/invariante_regresion.csv`

Una fila por celda completada, con el filtro D6.3. Antes de medir, la suite se
ejecuta contra el método original sin mutar, y se descartan los métodos que
fallan, porque un oráculo que falla sobre el código correcto no es un oráculo de
regresión válido.

| Columna | Significado |
|---|---|
| `suite_compilo` | Si la suite compiló |
| `metodos_validos`, `metodos_invalidos` | Nombres de los métodos, separados por `;` |
| `tasa_violacion` | Fracción de métodos descartados |
| `error_infraestructura` | Error del arnés al ejecutar, si lo hubo |
| `ms_meval`, `ms_sin_filtro` | Puntuación con y sin el filtro. Los veredictos por mutante de ambas suites están en `meval_por_mutante.csv` |

### `<modelo>/intentos_reemplazados.csv`

`intento` (etiqueta del ledger de origen), `sujeto`, `condicion`, `repeticion`,
`rc`, `minutos`, `finalizada_utc`, `corrida` (el directorio del intento
reemplazado), `error`, `reemplazada_por` (el directorio que la sustituyó en el
ledger definitivo) y `rc_en_ledger_final`.

## Brazo de generalización (DeepSeek)

- **Diseño.** 5 sujetos (`LocaleUtils.toLocale`,
  `PatternOptionBuilder.parsePattern`, `StringUtils.stripStart`,
  `CharSetUtils.squeeze` y `Conversion.intArrayToLong`) × 3 condiciones × 3
  repeticiones, con la misma semilla y la misma partición que qwen. Las filas de
  los otros 10 sujetos en `ms_por_sujeto.csv` están vacías porque no se
  ejecutaron.
- **Resultado.** En el ledger definitivo, entre 2026-07-31 00:37Z y 16:41Z, se
  completaron 35 de 45 celdas. Las 10 restantes son B y C de `PatternOptionBuilder`
  (B rep. 3 y C ×3) y de `Conversion` (B ×3 y C ×3), todas detenidas en la ronda
  0.
- **Intentos anteriores.** Los tres intentos previos están en `ledger/` con el
  prefijo `INVALID` y se resumen en `intentos_reemplazados.csv`: `intento1_preNormalize`
  (18 celdas), `intento2_v2` (45) e `intento3_v3_preAgranularity` (45). Se
  repitieron porque expusieron defectos del arnés que solo aparecen con un modelo
  que responde con clases completas. Ninguno de esos defectos afecta a los datos
  de qwen ([docs/INFORME_ESCALA_F7.md](../docs/INFORME_ESCALA_F7.md), §5).
- **Lectura.** `sujeto_medible` es aquí un criterio mecánico: indica que las tres
  condiciones tienen alguna medición, y lo cumplen 3 de 5 sujetos. El artículo
  habla de **2 de 5 sujetos con comparación fiable**, `StringUtils` y
  `CharSetUtils`, porque en `LocaleUtils` B y C no tienen oráculo válido en
  ninguna repetición: sus 0 salen de la regla de la Tabla 5, no de mutantes
  supervivientes. El brazo se reporta como no concluyente.

## Qué no se publica, y cómo regenerarlo

Para mantener la carpeta en unos 27 MB, de cada corrida se omite lo que se puede
reconstruir o ya está en otro lugar:

- Los logs de Maven (`mvn-*.log`). Su número es la métrica de costo, y queda
  registrado en `construccion_comun` y `construccion_atrib`.
- Los mutantes materializados y la comprobación de compilación de los mutantes
  (`mutants/`, `stillborn_check/`). El código de cada mutante está en
  `mutantes/<Sujeto>.json`, campo `mutated_method_src`.
- Los directorios de medición por mutante (`measure/`, `final_measure/`, `eval/`,
  `unfiltered/`), que contienen los XML de Surefire de cada ejecución contra cada
  mutante. El veredicto de cada mutante está en `measurement.json` y en
  `meval_por_mutante.csv`, también el de la suite sin filtrar.
- `signal_set.json`, que es idéntico en todas las corridas de un sujeto y se
  guarda una sola vez en `mutantes/`.

Con las corridas originales en `out/`, todo se regenera desde la raíz del
repositorio (solo biblioteca estándar):

```bash
python3 datos/exportar.py
```

## Notas

- Los `meta.json` conservan el campo `hostname` de la máquina, y los XML de
  Surefire conservan las propiedades del sistema del contenedor (`user.name`,
  `user.dir`). Se dejan tal como se generaron.
- Licencia de esta carpeta: ver [LICENSE](LICENSE).
