# Third-party components — reconstruction manifest

This study does **not** vendor third-party source into version control. Everything
below is referenced from its canonical upstream and reconstructed locally at build
time. The bundled copies currently present on the working machine are treated as
local working material only and are `.gitignore`d.

Rationale and policy: see FASE_0_ENTORNO.md §4.

| Component | Role | Upstream | Pinned ref | License |
|---|---|---|---|---|
| **MuTAP** | Source of the reimplemented algorithm (behavior repair, surviving-mutant loop) | https://github.com/ExpertiseModel/MuTAP | `57c38c0c13df2c4d2b5714491e2c67a6d0463928` (master) | None published (all rights reserved); referenced as prior work, source not redistributed |
| **ChatTester** | Reused Java validation harness (Maven exec, Surefire/log parsers, git sandbox, JavaParser context) | https://github.com/FudanSELab/ChatTester | `af8ea1c643a401317c54ee7936d829851d512109` (main) | None published (all rights reserved); referenced as prior work, source not redistributed |
| **Zappos zappos-json** | Primary experimental subject (`Strings.isNumber`) | https://github.com/Zappos/zappos-json | vendored inside ChatTester@`af8ea1c` (`Repos/Zappos_zappos-json`) | Apache-2.0 |
| **jInstagram** | Secondary subject (`MapUtils.toString`) | https://github.com/sachin-handiekar/jInstagram | vendored inside ChatTester@`af8ea1c` (`Repos/sachin-handiekar_jInstagram`) | MIT |
| **tabula-java** | Reserve subject (`Rectangle.verticalOverlapRatio`) | https://github.com/tabulapdf/tabula-java | vendored inside ChatTester@`af8ea1c` (`Repos/tabulapdf_tabula-java`) | MIT |
| **Defects4J** | Source of *projects only* — its bare git repositories are used to check out the Phase-7 subjects. Its own framework (Major, EvoSuite, Randoop, `defects4j` CLI) is **not** used | https://github.com/rjust/defects4j | `project_repos/` as populated by its `get_repos.sh` | MIT |
| **Apache Commons Lang** | Phase-7 subject project (9 of the 15 frozen subjects) | https://github.com/apache/commons-lang | tag `LANG_3_8_1` → `eb5b11a25c9e61f9b25a540682816ebb103b735c` | Apache-2.0 |
| **Apache Commons Codec** | Phase-7 subject project (5 of the 15 frozen subjects) | https://github.com/apache/commons-codec | tag `commons-codec-1.11` → `9ceef2231549e95f7868266f38b0c7e1a0a40ed4` | Apache-2.0 |
| **Apache Commons CLI** | Phase-7 subject project (1 of the 15 frozen subjects) | https://github.com/apache/commons-cli | tag `cli-1.4` → `f7153c3c10cc8060d3858a6a90d7ddccd0b3533e` | Apache-2.0 |
| **Apache Commons CSV** | Provisioned for Phase 7 but contributed no subject to the frozen set | https://github.com/apache/commons-csv | tag `csv-1.5-RC1` → `f76a1357057cd3caaf9b0904d9cc57ce384658a3` | Apache-2.0 |
| **JavaParser** | AST tooling for the mutator / assertion splitter / class-context analyzer | Maven Central `com.github.javaparser:javaparser-core:3.24.7` | 3.24.7 | Apache-2.0 / LGPL-3.0 (dual) |

## Notes on pinning

- SHAs above were read from the embedded `.git` of the bundled MuTAP/ChatTester trees
  present on the working machine (both had uncommitted local additions — the analysis
  reports and PDFs — now consolidated into `docs/` or excluded).
- **The three subjects are not standalone clones**: they are vendored *inside*
  ChatTester's own repository (`ChatTester/Repos/*`, no separate `.git`). Their
  authoritative snapshot is therefore ChatTester@`af8ea1c`, not a fresh upstream clone.
  Upstream URLs come from each subject's `pom.xml` `<scm>`/`<url>`.
- **Reproducibility caveat:** `RepoData/*.json` (ChatTester's extracted dataset) was
  produced from those bundled subjects (absolute paths `/Users/zhi/…`), which may differ
  from current upstream `HEAD`. The authoritative source of truth for the experiment is
  the bundled snapshot at the ChatTester SHA above, not a drifting upstream `HEAD`.
- The bundled third-party trees are **not** committed here; they remain on disk as
  `.gitignore`d working material (and keep their own embedded `.git`) during development.

## Phase-7 subjects (Apache Commons)

The Phase-7 subject set comes from a different route than the Phase 0–6 subjects, and
the distinction matters for reproduction:

- Phase 0–6 subjects are vendored inside ChatTester and reached through its bind mount.
- Phase 7 subjects are **checked out at pinned tags** by `mutap_java/d4j_provision.py`
  from Defects4J's bare repositories into `out/d4j_subjects/`, which is regenerable
  working material and is **not** versioned here. The resolved commit SHA of every
  project is recorded in `out/d4j_subjects/provision_manifest.json` at provisioning
  time, and the same SHAs are frozen into `mutap_java/subjects_f7.json` under
  `provenance`, which **is** versioned — so the exact subject snapshot behind every
  reported figure is auditable without redistributing any of that source.
- Defects4J is used strictly as a **source of well-formed Java projects**. None of its
  own assets (Major mutation framework, EvoSuite, Randoop, the `defects4j` CLI, its real
  fault data) participates in this study: mutants come from our own JavaParser-based
  operator set, and test execution goes through our own two-phase Maven harness.
