# mutap-java

![Java](https://img.shields.io/badge/Java-8%20(Temurin)-orange)
![Python](https://img.shields.io/badge/python-3.10-blue)
![LLM: Ollama](https://img.shields.io/badge/LLM-Ollama-black)
![License](https://img.shields.io/badge/license-MIT-green)

**Companion artifact for:** *Effect of Refinement Signals on Open-Source LLM
Test Oracles* — in Spanish, *Efecto de la señal de refinamiento en la calidad
de oráculos de prueba generados por modelos de lenguaje de código abierto*.

`mutap-java` reimplements **MuTAP**'s test-oracle generation and surviving-mutant
feedback loop for **Java**, running on a real Maven compile-and-execute validation
harness in the style of **ChatTester**. It is the research artifact of a study on
what kind of *signal* actually makes an LLM-generated test suite stronger.

The study compares three conditions that share every component except one — the
strengthening signal:

| Condition | Strengthening signal | Loop |
|---|---|---|
| **A** | none (unrefined baseline) | single pass |
| **B** | surviving mutants injected into the prompt (MuTAP's mechanism) | iterative |
| **C** | a semantic critic agent that never sees a mutant | iterative |

All three are scored on a **reserved half** of a frozen mutant set that no
condition is ever shown, so the comparison is not circular.

## Requirements

- Linux, Docker and Docker Compose
- [Ollama](https://ollama.com) running natively with a model pulled
  (`qwen2.5-coder:14b` was used for the reported results)
- ~10 GB of disk for the image, the Maven cache and the run artifacts

## Setup

Third-party trees are **not** redistributed here; reconstruct them from
[THIRD_PARTY.md](THIRD_PARTY.md) before building.

```bash
cp docker/.env.example docker/.env          # pick LLM_MODEL / LLM_BASE_URL
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml run --rm runner bootstrap
```

## Reproducing the experiment

Every phase ships an executable gate that runs against real Maven. Run them
before spending compute — if they pass, the harness is behaving as it did when
the reported results were produced.

```bash
R="docker compose -f docker/docker-compose.yml run --rm runner"

$R unit                # pure logic, host-only, no Maven or network
$R gate-f1             # inject → compile → execute → classify   (10/10)
$R gate-f2             # mutant generation + Mutation Score       (8/8)
$R gate-f3             # behavior repair                         (10/10)
$R gate-f4             # augmentation loop, scripted LLM         (10/10)
$R gate-f6-critic      # condition C + condition A's filter       (24/24)
$R gate-f7-partition   # disjoint signal/evaluation partition     (13/13)
```

A single run of one condition on one subject:

```bash
docker compose -f docker/docker-compose.yml run --rm \
  -e LLM_PROVIDER=local -e LLM_MODEL=qwen2.5-coder:14b \
  -e MUTAP_SUBJECT=Zappos_zappos-json -e MUTAP_CLASS=Strings -e MUTAP_METHOD=isNumber \
  -e MUTAP_PARTITION_SEED=20260728 \
  runner run-f4-real       # run-a-real → A,  run-c-real → C
```

The full grid (15 frozen subjects × 3 conditions × 3 repetitions) is resumable
and takes roughly 15 hours of unattended compute:

```bash
python3 -m mutap_java.d4j_provision          # from the host; see the guide below
docker compose -f docker/docker-compose.yml run -d --name f7-grid \
  -e LLM_MODEL=qwen2.5-coder:14b -e MUTAP_PARTITION_SEED=20260728 runner f7-grid
./progreso.sh                                # progress, read-only, safe anytime
docker compose -f docker/docker-compose.yml run --rm runner f7-analyze
```

## Results

Full analysis, dispersion, significance tests and threats to validity are in
[docs/INFORME_ESCALA_F7.md](docs/INFORME_ESCALA_F7.md). The two tables below —
reproduced with the paper's own numbering for cross-reference — summarize the
frozen subject set and the headline finding: how much of what each refinement
signal detects is exclusive to it.

**The 15 frozen experimental subjects**, checked out at pinned tags from
[Apache Commons Lang](https://github.com/apache/commons-lang/tree/LANG_3_8_1),
[Commons Codec](https://github.com/apache/commons-codec/tree/commons-codec-1.11) and
[Commons CLI](https://github.com/apache/commons-cli/tree/cli-1.4). *Mutantes
generados* is the raw output of the mutation operator before any filtering;
*mutantes tras deduplicación y filtrado* is the frozen signal set actually used
for scoring; *medible* marks whether the subject yielded a complete three-way
comparison in the main grid (`qwen2.5-coder:14b`) — the three "No" are the
`commons-codec` methods returning `byte[]`/`char[]`, whose generated assertions
compare against non-literal expected values that the repair strategy cannot
rebuild (see [docs/INFORME_ESCALA_F7.md §4](docs/INFORME_ESCALA_F7.md)).

| Proyecto | Clase | Método | Mutantes generados | Mutantes tras deduplicación y filtrado | Medible |
|---|---|---|---:|---:|:---:|
| commons-lang 3.8.1 | LocaleUtils | toLocale | 38 | 34 | Sí |
| commons-lang 3.8.1 | ArrayUtils | insert | 37 | 29 | Sí |
| commons-lang 3.8.1 | Fraction | getReducedFraction | 37 | 37 | Sí |
| commons-lang 3.8.1 | StringUtils | stripStart | 35 | 26 | Sí |
| commons-lang 3.8.1 | CharSetUtils | squeeze | 34 | 26 | Sí |
| commons-codec 1.11 | QuotedPrintableCodec | decodeQuotedPrintable | 34 | 30 | No |
| commons-cli 1.4 | PatternOptionBuilder | parsePattern | 32 | 24 | Sí |
| commons-lang 3.8.1 | DurationFormatUtils | formatDurationWords | 31 | 31 | Sí |
| commons-lang 3.8.1 | Conversion | intArrayToLong | 28 | 28 | Sí |
| commons-codec 1.11 | BinaryCodec | fromAscii | 28 | 24 | No |
| commons-codec 1.11 | Base64 | isBase64 | 23 | 23 | Sí |
| commons-codec 1.11 | URLCodec | decodeUrl | 23 | 19 | No |
| commons-lang 3.8.1 | ExceptionUtils | removeCommonFrames | 22 | 14 | Sí |
| commons-lang 3.8.1 | ClassUtils | toClass | 21 | 13 | Sí |
| commons-lang 3.8.1 | InheritanceUtils | distance | 21 | 13 | Sí |
| **Total** | | | **444** | **371** | **12/15** |

*Tabla 7. Sujetos experimentales.*
*Fuente: elaboración propia.*

**Complementarity between signals**, over the 12 measurable subjects: how many
mutants each condition kills that the other does not, on the reserved
evaluation half neither ever trains on. B is the mutant-injection signal
(MuTAP's mechanism); C is the semantic-critic signal, which never sees a
mutant.

| Sujeto | Relación | Solo B | Solo C | Ambos |
|---|---|---:|---:|---:|
| ArrayUtils.insert | cruzado | 1 | 4 | 7 |
| Fraction.getReducedFraction | B ⊃ C | 10 | 0 | 8 |
| CharSetUtils.squeeze | B ⊃ C | 7 | 0 | 3 |
| Conversion.intArrayToLong | B ⊃ C | 4 | 0 | 8 |
| LocaleUtils.toLocale | B ⊃ C | 1 | 0 | 0 |
| ClassUtils.toClass | C ⊃ B | 0 | 1 | 1 |
| InheritanceUtils.distance | C ⊃ B | 0 | 1 | 4 |
| StringUtils.stripStart | idénticos | 0 | 0 | 7 |
| PatternOptionBuilder.parsePattern | idénticos | 0 | 0 | 5 |
| DurationFormatUtils.formatDurationWords | idénticos | 0 | 0 | 15 |
| Base64.isBase64 | idénticos | 0 | 0 | 9 |
| ExceptionUtils.removeCommonFrames | idénticos | 0 | 0 | 3 |
| **Total** | | **23** | **6** | **70** |

*Tabla 5. Composición de los conjuntos de mutantes detectados: señal de
mutantes frente a señal semántica.*
*Fuente: elaboración propia.*

Only 1 of 12 subjects shows the cross-pattern (each signal killing something
the other cannot) that motivated comparing them in the first place, and it
does not hold across all three repetitions of that subject — see
[docs/INFORME_ESCALA_F7.md](docs/INFORME_ESCALA_F7.md) for the paired
significance tests (Wilcoxon exact, p = 0.297) and the reproducibility
caveat behind that number.

## Documentation

| Document | Contents |
|---|---|
| [docs/INFORME_ARQUITECTURA_REPLICACION.md](docs/INFORME_ARQUITECTURA_REPLICACION.md) | **Start here to run or extend the system.** Architecture, data flow, inputs and outputs, components, design patterns, and the replication traps |
| [docs/DIAGRAMAS_ARQUITECTURA.md](docs/DIAGRAMAS_ARQUITECTURA.md) | Pipeline figures (Mermaid), with a stage-by-stage correspondence against MuTAP's own figure |
| [docs/INFORME_EVIDENCIA.md](docs/INFORME_EVIDENCIA.md) | Qualitative evidence that the reimplemented mechanism reproduces the algorithmic pattern of the sources |
| [docs/INFORME_ABLACION_ABC.md](docs/INFORME_ABLACION_ABC.md) | The A/B/C ablation: what each refinement layer contributes, and whether a semantic critic can replace the mutant signal |
| [docs/INFORME_ESCALA_F7.md](docs/INFORME_ESCALA_F7.md) | Scale study over 15 subjects with the signal/evaluation partition active, plus a second-model generalisation arm |
| [docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md) | Decision record for the model choice |
| [THIRD_PARTY.md](THIRD_PARTY.md) · [NOTICE](NOTICE) | Provenance and attribution of every referenced third-party work |

Reports are written in Spanish; code, identifiers and commit history are in English.

## Repository policy

Only original code and documents are versioned here. MuTAP, ChatTester, the
subject projects and the papers are **not** redistributed — they are referenced
and reconstructed from [THIRD_PARTY.md](THIRD_PARTY.md). Run artifacts under
`out/` are regenerable and are not versioned either; the frozen experimental
design that produced the reported figures (`mutap_java/subjects_f7.json`,
including the pinned commit of every subject project) **is** versioned, so any
reported number can be traced to its exact inputs.

## License

[MIT](LICENSE) for the contents of this repository. Third-party works retain
their own licenses; see [NOTICE](NOTICE).

## Citation

```bibtex
@software{mutap_java,
  author = {Alape, Cristian},
  title  = {mutap-java: mutation-guided and critic-guided test oracle
            generation for Java},
  year   = {2026},
  url    = {https://github.com/criss201x/mutap-java}
}
```

This work builds on two prior studies, neither of which is redistributed here:

- Dakhel et al., *Effective Test Generation Using Pre-trained Large Language
  Models and Mutation Testing*, Information and Software Technology, 2024
  ([arXiv:2308.16557](https://arxiv.org/abs/2308.16557))
- Yuan et al., *No More Manual Tests? Evaluating and Improving ChatGPT for Unit
  Test Generation*, 2023 ([arXiv:2305.04207](https://arxiv.org/abs/2305.04207))
