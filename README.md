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
- [FASE_5_VERIFICACION.md](FASE_5_VERIFICACION.md) — Phase 5: verification (2nd subject, real-LLM runs, evidence report).
- [FASE_6_ABLACION_ABC.md](FASE_6_ABLACION_ABC.md) — Phase 6: the A/B/C ablation — same trunk, one variable (the strengthening signal), with condition C's semantic critic.
- [FASE_7_ESCALA_Y_PARTICION.md](FASE_7_ESCALA_Y_PARTICION.md) — Phase 7 (planned): scale to 12–15 subjects, and the disjoint signal/evaluation partition that removes B's structural advantage.
- [docs/INFORME_EVIDENCIA.md](docs/INFORME_EVIDENCIA.md) — **the project's culminating deliverable**: qualitative evidence report confirming the three verification patterns against real LLM runs on both subjects.
- [docs/INFORME_ABLACION_ABC.md](docs/INFORME_ABLACION_ABC.md) — **Phase 6's deliverable**: the A/B/C ablation report — what each refinement layer contributes, and whether a semantic critic can replace the surviving-mutant signal.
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

## The real experiment run (with an actual model)

Model choice, connectivity design (host-native Ollama via `network_mode: host`,
verified with `LLM-CHECK OK`), and rationale are in
[docs/DECISION_MODELO_LLM.md](docs/DECISION_MODELO_LLM.md). Prerequisite: Ollama
running natively on the host (`ollama serve`) with the chosen model pulled.

```bash
# 0) Start Ollama on the host if it isn't running (separate terminal, or as a
#    service). Confirm the model is present:
ollama list | grep qwen2.5-coder

# 1) docker/.env holds your local config (gitignored; copy from .env.example if
#    missing). Defaults to LLM_PROVIDER=local, LLM_MODEL=qwen2.5-coder:14b.
cp -n docker/.env.example docker/.env   # first time only

# 2) Rebuild if the image is stale (code changes require this; env changes don't)
docker compose -f docker/docker-compose.yml build

# 3) Connectivity smoke test (one trivial call, confirms the wiring end to end)
docker compose -f docker/docker-compose.yml run --rm runner llm-check
#    -> should print: LLM-CHECK OK (Ns)

# 4) The real augmentation loop against Strings.isNumber (default subject). No
#    fixed pass/fail table (unlike gate-f4): reports rounds.jsonl, final MS, and
#    every LLM call (prompt/response/timing) logged to llm_calls.jsonl. Repeat
#    this command (fresh timestamped out dir each time) >=3 times before
#    drawing conclusions.
docker compose -f docker/docker-compose.yml run --rm runner run-f4-real

# 4b) Same, but for the second subject (MapUtils.toString, jInstagram -- a
#     different Maven project, F5's portability check). Expect a thin loop: its
#     signal set has only 1 mutant, so 0-1 augmentation rounds is normal, not a
#     failure -- see FASE_5_VERIFICACION.md §2.
#
#     IMPORTANT: Compose only forwards env vars declared in docker-compose.yml's
#     `environment:` block (MUTAP_SUBJECT/CLASS/METHOD are declared there with
#     ${VAR:-default} substitution). Just exporting/prefixing a shell var before
#     `docker compose run` does NOT reach the container by itself, and silently
#     falls back to the isNumber default instead of erroring -- verified the
#     hard way on 2026-07-25. Use `-e` instead: it's a literal CLI argument, so
#     it works reliably regardless of sudo or docker/.env state.
docker compose -f docker/docker-compose.yml run --rm \
  -e MUTAP_SUBJECT=sachin-handiekar_jInstagram -e MUTAP_CLASS=MapUtils -e MUTAP_METHOD=toString \
  runner run-f4-real
```

If containers were pruned and the image needs a full rebuild, run step 2 first;
steps 0/1 are host-side and container-independent.

## Phase 5 — second subject (portability) and String repair

```bash
# Behavior repair on a String-returning method (MapUtils.toString, jInstagram)
# -- no LLM involved, deterministic control cases exercising the REWRITE path
# (ComparisonFailure) that isNumber's boolean oracle never needed, including the
# empty-string edge case. Prints F5-REPAIR-GATE PASS (9/9) on success.
docker compose -f docker/docker-compose.yml run --rm runner gate-f5-repair
```

## Phase 6 — the A/B/C ablation (conditions A and C)

One variable changes across the three conditions: the **strengthening signal**.
The trunk (zero-shot generator + compile-repair) is constant in all three;
behavior repair is the A ↔ (B, C) frontier; the signal is the only B ↔ C
difference. Design, decisions and the pre-registered analysis are in
[FASE_6_ABLACION_ABC.md](FASE_6_ABLACION_ABC.md).

```bash
# Deterministic gate first (no real model, no cost): condition C's loop end to
# end with a scripted critic, plus condition A's regression-oracle filter.
# Verifies that a factually wrong critic proposal is corrected by behavior
# repair rather than trusted, that the loop stops for the declared reason, and
# that measurement over the signal set happens post-hoc (the anti-circularity
# guarantee). Prints GATE-F6-CRITIC PASS (20/20).
docker compose -f docker/docker-compose.yml run --rm runner gate-f6-critic

# Condition A (real model): single-pass generation, compile-repair only, no
# behavior repair, no iteration. Reports the regression-violation rate as a
# first-class metric -- it quantifies what behavior repair contributes.
docker compose -f docker/docker-compose.yml run --rm runner run-a-real

# Condition C (real model): same trunk as B, but the strengthening signal is a
# semantic critic that never sees a mutant. Writes critic_audit.md for the
# manual construct-validity inspection (rubric in FASE_6 §5.2).
docker compose -f docker/docker-compose.yml run --rm runner run-c-real
```

Condition **B** is not re-run: its three repetitions from Phase 5
(`out/f4-real/`) are its data, produced with the same deterministic mutator and
the same signal set. Both new commands take `-e MUTAP_SUBJECT/CLASS/METHOD`
exactly like `run-f4-real`.

The critic's isolation is enforced by architecture, not prompt discipline:
`mutap_java/critic_agent.py` receives only the focal source, the signature and
the current assertion text, and imports nothing execution- or mutation-related —
a unit test asserts that import list mechanically, so crossing the barrier is a
test failure rather than a code-review oversight.

## Inspecting results

Every gate writes its artifacts under `out/<gate>/<UTC-timestamp>/` (bind-mounted
to the host, gitignored except for evidence explicitly frozen as test fixtures):
compile/test logs, generated `.java` sources, the raw Surefire XML, the mutants
and `signal_set.json` (F2), and a `gate-result.json` with the pass/fail of every
individual check. `docker compose -f docker/docker-compose.yml run --rm runner help`
lists every available command.
