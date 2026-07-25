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
- [FASE_1_ARNES.md](FASE_1_ARNES.md) — Phase 1: minimal inject-compile-execute-classify harness, no LLM.
- [FASE_2_MUTANTES.md](FASE_2_MUTANTES.md) — Phase 2: mutant generation (JavaParser) + Mutation Score.
- [FASE_3_REPARACION.md](FASE_3_REPARACION.md) — Phase 3: behavior repair (Intended Behavior Repair) on the AST.
- [FASE_4_BUCLE.md](FASE_4_BUCLE.md) — Phase 4: the augmentation loop (Algorithm 1), surviving-mutant feedback.
- [docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md) — decision record for the LLM choice (`qwen2.5-coder:14b`) for the real verification run.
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

## Phase 1 — harness gate (real subject, no LLM)

```bash
# Host-only unit tests: model / surefire parser / shell / maven timeout / mutation
# aggregation. No Maven, no mounted subjects, no network -- pure Python + stdlib.
docker compose -f docker/docker-compose.yml run --rm runner unit

# End-to-end: injects synthetic probes into Strings.isNumber (Zappos), compiles
# and runs them with real Maven, and checks the Surefire verdicts (pass /
# assertion failure with expected-actual / runtime error) and the compile-failure
# path. Prints GATE-F1 PASS (10/10) on success.
docker compose -f docker/docker-compose.yml run --rm runner gate-f1
```

## Phase 2 — mutant generation + Mutation Score

```bash
# Generates ~35 one-operator mutants of Strings.isNumber with our JavaParser tool,
# filters out the ones that don't compile, measures the Mutation Score with the
# FixtureLLM's seed test, and checks three hand-picked mutants against a verdict
# reasoned from the source. Prints GATE-F2 PASS (8/8) on success.
docker compose -f docker/docker-compose.yml run --rm runner gate-f2
```

## Phase 3 — behavior repair (Intended Behavior Repair)

```bash
# Splits an adversarial control test method into per-assertion probes, runs them
# against the pristine (unmutated) Strings.isNumber, and repairs/discards each
# assertion from the real verdict: a correct one is kept, a divergent boolean is
# flipped, a divergent assertEquals is rewritten with the real observed value,
# and one that throws is discarded. Checks the reconstructed method compiles and
# PASSES against the original PUT (the regression-oracle invariant). Prints
# GATE-F3 PASS (10/10) on success.
docker compose -f docker/docker-compose.yml run --rm runner gate-f3
```

## Phase 4 — augmentation loop (Algorithm 1)

```bash
# Runs the full loop with a deterministic scripted LLM (no real model): generate
# an initial suite, measure MS over the frozen signal set, then round by round
# take a surviving mutant, inject it into the prompt, refine the new test against
# the original PUT, add it to the suite, and re-measure. Verifies the surviving
# mutants get injected (pattern 2) and MS rises monotonically round to round
# (pattern 3), stopping when unused survivors are exhausted (MS 0.741 -> 0.889,
# ceiling < 1.0 due to equivalent mutants). Prints GATE-F4 PASS (10/10). Slow:
# several MS measurements over the signal set.
docker compose -f docker/docker-compose.yml run --rm runner gate-f4
```

The real-LLM run is a later step: model choice is deferred, so the loop is built
and verified with the scripted double first; wiring a real provider changes only
the quality of the generated tests, not the machinery.

## Inspecting results

Every gate writes its artifacts under `out/<gate>/<UTC-timestamp>/` (bind-mounted
to the host, gitignored except for evidence explicitly frozen as test fixtures):
compile/test logs, generated `.java` sources, the raw Surefire XML, the mutants
and `signal_set.json` (F2), and a `gate-result.json` with the pass/fail of every
individual check. `docker compose -f docker/docker-compose.yml run --rm runner help`
lists every available command.
