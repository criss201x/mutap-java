#!/usr/bin/env bash
# Dispatch for the runner container. Phase-0 exposes the two gates; later phases
# add the orchestrator entry.
set -euo pipefail

cmd="${1:-help}"
case "$cmd" in
  bootstrap)
    shift
    exec /opt/mutap/docker/bootstrap.sh "$@"
    ;;
  gate-llm)
    exec python3 /opt/mutap/mutap_java/tests/test_fixture_llm.py
    ;;
  unit)
    exec python3 /opt/mutap/mutap_java/tests/run_unit.py
    ;;
  gate-f1)
    exec python3 -m mutap_java.gate_f1
    ;;
  gate-f2)
    exec python3 -m mutap_java.gate_f2
    ;;
  gate-f3)
    exec python3 -m mutap_java.gate_f3
    ;;
  gate-f4)
    exec python3 -m mutap_java.gate_f4
    ;;
  llm-check)
    exec python3 -m mutap_java.llm_check
    ;;
  run-f4-real)
    exec python3 -m mutap_java.run_experiment
    ;;
  gate-f5-repair)
    exec python3 -m mutap_java.gate_f5_repair
    ;;
  diagnostic-prompt-hint)
    exec python3 -m mutap_java.diagnostic_prompt_hint
    ;;
  gate-f6-critic)
    exec python3 -m mutap_java.gate_f6_critic
    ;;
  gate-f7-partition)
    exec python3 -m mutap_java.gate_f7_partition
    ;;
  d4j-provision)
    exec python3 -m mutap_java.d4j_provision
    ;;
  f7-analyze)
    exec python3 -m mutap_java.analyze_grid
    ;;
  f7-grid)
    exec python3 -m mutap_java.run_grid
    ;;
  f7-survey)
    exec python3 -m mutap_java.subject_survey
    ;;
  f7-screen)
    exec python3 -m mutap_java.subject_screen
    ;;
  run-a-real)
    exec python3 -m mutap_java.run_a
    ;;
  run-c-real)
    exec python3 -m mutap_java.run_c
    ;;
  help)
    cat <<'EOF'
mutap-on-chattester runner
  bootstrap [subject]   warm .m2 + green baseline (default: Zappos_zappos-json)
  gate-llm              deterministic LLM double returns a parseable Java method
  unit                  host-only unit tests (all pure logic, no Maven)
  gate-f1               end-to-end harness gate against Strings.isNumber (Zappos)
  gate-f2               mutant generation + Mutation Score gate (Strings.isNumber)
  gate-f3               behavior repair gate (KEEP/FLIP/REWRITE/DISCARD, Strings.isNumber)
  gate-f4               augmentation loop gate (Algorithm 1, scripted LLM, Strings.isNumber)
  llm-check             connectivity smoke test for the REAL configured LLM (network call)
  run-f4-real           REAL experiment run: the loop driven by LLM_PROVIDER (no fixed
                         pass/fail table -- reports results, logs every LLM call)
  gate-f5-repair         behavior repair on the 2nd subject (MapUtils.toString, jInstagram):
                         String REWRITE path, amplitude/portability check
  diagnostic-prompt-hint retest m014/m027 with an enriched prompt (real LLM); diagnostic
                         evidence for docs/INFORME_EVIDENCIA.md, not a gate
  gate-f6-critic         F6 ablation gate: condition C's loop with a scripted critic
                         (no real model) + condition A's regression-oracle filter
  gate-f7-partition      F7 gate: disjoint signal/eval partition -- proves B is seeded
                         only from M_signal and scored only on the reserved half
  d4j-provision          F7: clone the subject projects from Defects4J's repos at
                         pinned tags (Defects4J as a source of projects, not a framework)
  f7-analyze             F7: reduce the grid to the report's tables (reserved-half
                         MS per condition, B-vs-C complementarity)
  f7-grid                F7 main grid: frozen subjects x {A,B,C} x reps, partition
                         active; resumable via out/f7_grid_ledger.json
  f7-survey              F7 stage 1: raw mutation surface of every focal method (no LLM)
  f7-screen              F7 stage 2: admit candidates by headroom, MS(A) in [0.30, 0.75]
  run-a-real             REAL run, condition A: single-pass generation, compile-repair
                         only, no behavior repair, no iteration (F6 baseline)
  run-c-real             REAL run, condition C: same trunk as B, but the strengthening
                         signal is the semantic critic (never sees mutants)
  bash                  interactive shell
  <cmd...>              run an arbitrary command
EOF
    ;;
  *)
    exec "$@"
    ;;
esac
