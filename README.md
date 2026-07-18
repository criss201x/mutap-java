# MuTAP-on-ChatTester

Reimplementation of **MuTAP**'s test-oracle generation and surviving-mutant
feedback loop for **Java** subjects, running on top of **ChatTester**'s real
Maven compile/execute validation harness. Research study on test oracles.

**Goal:** qualitatively confirm that the mechanism reproduces the algorithmic
pattern described in the sources — behavior repair fixes/discards divergent
assertions; the loop detects surviving mutants of a frozen signal set and injects
them into the prompt; successive rounds strengthen the suite. *Not* a numeric
replication (LLM drift makes exact numbers unreachable by design).

## Documents

- [PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md](PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md) — overall migration plan (what is reused / reimplemented / discarded).
- [FASE_0_ENTORNO.md](FASE_0_ENTORNO.md) — Phase 0: reproducible environment plan and locked decisions.
- [THIRD_PARTY.md](THIRD_PARTY.md) / [NOTICE](NOTICE) — provenance and attribution of referenced third-party work.
- Source-analysis reports (Spanish): [docs/INFORME_ANALISIS_MuTAP.md](docs/INFORME_ANALISIS_MuTAP.md), [docs/INFORME_ARQUITECTURA_CHATTESTER.md](docs/INFORME_ARQUITECTURA_CHATTESTER.md) (moved out of the third-party trees, which are embedded git repos and `.gitignore`d).

## Repository policy

Only original code and documents are versioned here. MuTAP, ChatTester, the subject
projects, and the papers are **not** redistributed — they are referenced and
reconstructed via [THIRD_PARTY.md](THIRD_PARTY.md). Hosting is local for now with a
strict separation kept from day one, so publishing later needs no history rewrite.

## Phase 0 — environment (Docker)

Everything runs inside a single reproducible image (Temurin JDK 8 + pinned Maven +
Python + English locale, which the harness's error parsers require). Build context
is the repo root; third-party trees are bind-mounted read-only at runtime, never
baked into the image.

```bash
# Build the toolchain image
docker compose -f docker/docker-compose.yml build

# Gate 1 — dependency warm-up + green baseline on a pristine subject
docker compose -f docker/docker-compose.yml run --rm runner bootstrap Zappos_zappos-json

# Gate 2 — deterministic LLM double returns a parseable Java test method
docker compose -f docker/docker-compose.yml run --rm runner gate-llm
```

The LLM is deferred: by default `LLM_PROVIDER=fixture` (a canned, deterministic
double) so the whole harness can be built and verified with no real model and no
cost. Real providers are selected later purely via environment variables.
