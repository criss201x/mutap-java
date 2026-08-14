# mutap-java

![Java](https://img.shields.io/badge/Java-8%20(Temurin)-orange)
![Python](https://img.shields.io/badge/python-3.10-blue)
![LLM: Ollama](https://img.shields.io/badge/LLM-Ollama-black)
![License](https://img.shields.io/badge/license-MIT-green)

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
