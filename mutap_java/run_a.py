#!/usr/bin/env python3
"""Condition A of the F6 ablation: the unrefined baseline.

The model generates the test suite in ONE pass from the same zero-shot initial
prompt the whole trunk uses (D6.1). No execution-anchored assertion repair, no
iteration, no signal of any kind. It measures how much any form of refinement
adds over raw generation.

What A DOES keep is compile-repair, and this is not a concession -- it is what
makes A interpretable (D6.2, FASE_6_ABLACION_ABC.md §2.2). Compile-repair is
syntactic: it fixes imports, types and syntax so the suite runs at all. A suite
that does not compile scores a trivially null MS, and that null says nothing
about assertion quality, only that there was a syntax error. Without it, most of
A's measurements would be non-measurements and the A-vs-(B,C) contrast would
degenerate into "compiled or not". Feeding the compiler's message back leaks no
semantic information: javac never executes the focal method, so it cannot reveal
what an assertion's correct value would be.

What A does NOT have is behavior repair -- the semantic anchoring of assertion
values to the PUT's real output. That is the A <-> (B,C) frontier.

Measurement is post-hoc and applies the D6.3 regression-oracle filter; see
measure_suite.py for why the unfiltered score is not interpretable.

Subject via environment (same as run_experiment.py):
  MUTAP_SUBJECT / MUTAP_CLASS / MUTAP_METHOD
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import maven, measure_suite, orchestrator, partition, prompts, sandbox, shell, subject
from mutap_java.llm import LoggingLLM, make_llm

SUBJECT = os.environ.get("MUTAP_SUBJECT", "Zappos_zappos-json")
CLASS_NAME = os.environ.get("MUTAP_CLASS", "Strings")
METHOD_NAME = os.environ.get("MUTAP_METHOD", "isNumber")

#: F7 D7.5 -- with a seed, this condition is scored ONLY on the reserved
#: evaluation half, the same half B is scored on, so the three are comparable.
PARTITION_SEED = os.environ.get("MUTAP_PARTITION_SEED", "").strip()


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "a-real" / f"{CLASS_NAME}_{METHOD_NAME}" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    entry = None  # resolved inside the sandbox: the d4j source reads it from the checkout
    focal_fqn = None

    provider = os.environ.get("LLM_PROVIDER", "fixture")
    model = os.environ.get("LLM_MODEL", "")
    llm = LoggingLLM(make_llm(), out_dir / "llm_calls.jsonl")

    print(f"== Condition A (no refinement): {SUBJECT} :: {CLASS_NAME}.{METHOD_NAME} ==")
    print(f"   provider={provider} model={model!r}")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        entry = subject.load_entry_for_run(ws.root, repodata_path(), CLASS_NAME, METHOD_NAME)
        focal_fqn = f"{entry.package_name}.{CLASS_NAME}"
        print(f"   focal: {focal_fqn}.{entry.method_statement}")
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)
        suite_class = shell.test_class_name(CLASS_NAME)

        print("-- generating + freezing the signal set (measuring instrument only) --")
        signal_set = measure_suite.build_frozen_signal_set(
            ws, entry, focal_path, SUBJECT, focal_fqn, out_dir
        )
        if PARTITION_SEED:
            signal_set = partition.partition_signal_set(signal_set, seed=int(PARTITION_SEED))
            (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")
        scored_on = measure_suite.scoring_mutants(signal_set, PARTITION_SEED)
        print(f"   {len(signal_set['mutants'])} mutants in the signal set; "
              f"scored on {len(scored_on)}"
              + (f" (reserved eval half, seed={PARTITION_SEED})" if PARTITION_SEED else " (whole set, pre-F7)"))

        print("-- single-pass generation (no behavior repair, no iteration) --")
        prompt = prompts.initial_prompt(
            entry.package_name, CLASS_NAME, entry.method_statement, entry.method_body
        )
        (out_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
        response = llm.complete(orchestrator.SYSTEM_WRITE, prompt)
        (out_dir / "response.java").write_text(response, encoding="utf-8")

        method = orchestrator.rename_test_method(
            orchestrator.normalize_to_single_method(
                orchestrator.extract_method(response), "test_condition_a"),
            "test_condition_a",
        )

        extra_imports: list = []

        def imports() -> str:
            return orchestrator.merge_imports(entry.test_import, extra_imports)

        def compile_fn(candidate: str) -> tuple:
            rendered = shell.render_shell(entry.package_name, suite_class, imports())
            path = subject.test_source_path(ws.root, entry.package_name, suite_class)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(shell.inject(rendered, candidate), encoding="utf-8")
            ok, log = maven.compile_only(ws.root, out_dir / "compile_repair")
            err = "" if ok else (log.read_text(encoding="utf-8")[-1500:] if log.exists() else "compile failed")
            return ok, err

        def reprompt_fn(candidate: str, error: str) -> str:
            raw = llm.complete(orchestrator.SYSTEM_REPAIR,
                               orchestrator.repair_prompt(candidate, error))
            body, imps = orchestrator.split_imports(orchestrator.extract_method(raw))
            for imp in imps:
                if imp not in extra_imports:
                    extra_imports.append(imp)
            return orchestrator.rename_test_method(body, "test_condition_a")

        cr = orchestrator.compile_repair(method, compile_fn, reprompt_fn, budget=orchestrator.COMPILE_REPAIR_BUDGET)
        ws.reset()

        if cr.test is None:
            print(f"   suite never compiled after {cr.attempts} attempts -- A is unmeasurable here")
            (out_dir / "loop_result.json").write_text(
                json.dumps({"compiled": False, "compile_error": cr.last_error, "ms": None}, indent=2),
                encoding="utf-8",
            )
            return 1

        suite_methods = [cr.test]
        (out_dir / "final_suite_methods.java").write_text("\n\n".join(suite_methods), encoding="utf-8")

        print("-- post-hoc measurement (regression-oracle filter, D6.3) --")
        measurement = measure_suite.measure_final_suite(
            ws, entry, suite_methods, scored_on, out_dir / "mutants",
            out_dir, SUBJECT, filter_invalid=True, imports=imports(),
        )

        rendered = shell.render_shell(entry.package_name, suite_class, imports())
        (out_dir / "final_suite.java").write_text(
            shell.inject(rendered, "\n\n".join(suite_methods)), encoding="utf-8"
        )

    (out_dir / "measurement.json").write_text(json.dumps(measurement.to_json(), indent=2), encoding="utf-8")
    meta = {
        "condition": "A", "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "llm_provider": provider, "llm_model": model,
        "compile_attempts": cr.attempts,
        "partition_seed": int(PARTITION_SEED) if PARTITION_SEED else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    v = measurement.validity
    print("\n== Done (condition A) ==")
    print(f"   compile attempts       = {cr.attempts}")
    print(f"   regression violations  = {len(v.invalid_methods)}/{v.n_total} (rate: {v.violation_rate})")
    print(f"   MS (valid tests only)  = {measurement.ms}")
    if measurement.ms_unfiltered is not None:
        print(f"   MS unfiltered          = {measurement.ms_unfiltered}  <- NOT interpretable, spurious kills")
    print(f"   out                    = {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
