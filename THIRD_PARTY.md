# Third-party components — reconstruction manifest

This study does **not** vendor third-party source into version control. Everything
below is referenced from its canonical upstream and reconstructed locally at build
time. The bundled copies currently present on the working machine are treated as
local working material only and are `.gitignore`d.

Rationale and policy: see [FASE_0_ENTORNO.md](FASE_0_ENTORNO.md) §4.

| Component | Role | Upstream | Pinned ref | License |
|---|---|---|---|---|
| **MuTAP** | Source of the reimplemented algorithm (behavior repair, surviving-mutant loop) | https://github.com/ExpertiseModel/MuTAP | `57c38c0c13df2c4d2b5714491e2c67a6d0463928` (master) | None published (all rights reserved); referenced as prior work, source not redistributed |
| **ChatTester** | Reused Java validation harness (Maven exec, Surefire/log parsers, git sandbox, JavaParser context) | https://github.com/FudanSELab/ChatTester | `af8ea1c643a401317c54ee7936d829851d512109` (main) | None published (all rights reserved); referenced as prior work, source not redistributed |
| **Zappos zappos-json** | Primary experimental subject (`Strings.isNumber`) | https://github.com/Zappos/zappos-json | vendored inside ChatTester@`af8ea1c` (`Repos/Zappos_zappos-json`) | Apache-2.0 |
| **jInstagram** | Secondary subject (`MapUtils.toString`) | https://github.com/sachin-handiekar/jInstagram | vendored inside ChatTester@`af8ea1c` (`Repos/sachin-handiekar_jInstagram`) | MIT |
| **tabula-java** | Reserve subject (`Rectangle.verticalOverlapRatio`) | https://github.com/tabulapdf/tabula-java | vendored inside ChatTester@`af8ea1c` (`Repos/tabulapdf_tabula-java`) | MIT |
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
