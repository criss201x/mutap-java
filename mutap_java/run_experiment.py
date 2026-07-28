#!/usr/bin/env python3
"""Real experiment run: the augmentation loop (Algorithm 1) driven by the
configured LLM (LLM_PROVIDER, default 'local' via docker/.env -- see
docs/DECISION_MODELO_LLM.md for the model choice and connectivity design).

Unlike gate_f4.py (a deterministic, hermetic regression gate using ScriptedLLM
with a FIXED predicted trajectory), this is the actual scientific run: it
reports results without asserting a fixed pass/fail table, since a real model's
exact trajectory over the signal set is not a closed prediction the way the
scripted double's is. FASE_4_BUCLE.md §3 gives the reasoned ceiling for
isNumber (24/27 = 0.8889, three equivalent mutants) -- compare the run's final
MS against it, don't require hitting it exactly; verification here is
qualitative (did behavior repair fix/discard correctly, did surviving mutants
get injected into subsequent prompts, did MS rise round to round), matching the
project's stated goal (PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md).

Every LLM call (initial prompt, augmented prompts, and compile-repair
re-prompts, which previously weren't persisted anywhere) is logged to
out_dir/llm_calls.jsonl with the full prompt, response, and wall-clock time
(LoggingLLM in llm.py) -- orchestrator.py is unaware logging is happening.

Run inside the container: needs Maven, JDK 8, the ChatTester mount, and network
reaching LLM_BASE_URL. The sources' practice is >=3 repetitions per subject
before drawing conclusions -- this script starts a fresh, independent run each
time (new timestamped out_dir), so just invoke it repeatedly.

Subject is chosen via environment (F5, D5.2), default isNumber (Zappos):
  MUTAP_SUBJECT   e.g. "Zappos_zappos-json" | "sachin-handiekar_jInstagram"
  MUTAP_CLASS     e.g. "Strings" | "MapUtils"
  MUTAP_METHOD    e.g. "isNumber" | "toString"
Everything else (package, JUnit version, seed imports) comes from that
subject's RepoData entry -- nothing else needs to change per subject.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import measure_suite, mutation, orchestrator, partition, sandbox, subject
from mutap_java.llm import LoggingLLM, make_llm

SUBJECT = os.environ.get("MUTAP_SUBJECT", "Zappos_zappos-json")
CLASS_NAME = os.environ.get("MUTAP_CLASS", "Strings")
METHOD_NAME = os.environ.get("MUTAP_METHOD", "isNumber")

#: F7 D7.4/D7.5. With a seed set, B draws its seeds ONLY from M_signal and the
#: reported score comes ONLY from the reserved M_eval, which removes the
#: structural advantage it had through F6 (it was scored on the very mutants it
#: was shown -- FASE_7 §1.2). Unset means the pre-F7 behaviour, kept so F5/F6
#: runs remain reproducible; the two are NOT comparable and must never share a
#: table.
PARTITION_SEED = os.environ.get("MUTAP_PARTITION_SEED", "").strip()

# Reasoned only for isNumber (FASE_4_BUCLE.md §3: 4 killable + 3 equivalent
# mutants out of the frozen 27); a different subject's ceiling depends on its
# own signal set and isn't a closed prediction the way isNumber's is -- so this
# is shown only as a point of comparison, never asserted.
_REASONED_CEILINGS = {("Zappos_zappos-json", "Strings", "isNumber"): 24 / 27}


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f4-real" / f"{CLASS_NAME}_{METHOD_NAME}" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    entry = None  # resolved inside the sandbox: the d4j source reads it from the checkout
    focal_fqn = None

    provider = os.environ.get("LLM_PROVIDER", "fixture")
    model = os.environ.get("LLM_MODEL", "")
    if provider == "fixture":
        print(
            "WARNING: LLM_PROVIDER=fixture -- this will just replay the canned seed "
            "fixture on every round, not a real model. Set LLM_PROVIDER=local in "
            "docker/.env for the real run (see docs/DECISION_MODELO_LLM.md)."
        )
    llm = LoggingLLM(make_llm(), out_dir / "llm_calls.jsonl")

    print(f"== Real run: {SUBJECT} :: {CLASS_NAME}.{METHOD_NAME} ==")
    print(f"   provider={provider} model={model!r}")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        entry = subject.load_entry_for_run(ws.root, repodata_path(), CLASS_NAME, METHOD_NAME)
        focal_fqn = f"{entry.package_name}.{CLASS_NAME}"
        print(f"   focal: {focal_fqn}.{entry.method_statement}")
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)

        print("-- generating + freezing signal set --")
        mutants_dir = out_dir / "mutants"
        raw = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
        deduped = mutation.dedup(raw, mutants_dir)
        ws.commit("baseline before stillborn filter")
        checked = mutation.filter_stillborn(ws, mutants_dir, deduped, focal_path, out_dir)
        signal_set = mutation.build_signal_set(SUBJECT, focal_fqn, entry.method_statement, checked, mutants_dir)

        if PARTITION_SEED:
            signal_set = partition.partition_signal_set(signal_set, seed=int(PARTITION_SEED))
            loop_mutants = partition.select(signal_set, "signal")
            eval_mutants = partition.select(signal_set, "eval")
            balance = partition.describe(signal_set)
            print(f"   partition seed={PARTITION_SEED}: "
                  f"{len(loop_mutants)} signal / {len(eval_mutants)} eval (disjoint)")
            print(f"   operator balance: {balance}")
            if not signal_set["partition"]["partitionable"]:
                print(f"   WARNING: fewer than {partition.MIN_MUTANTS_TO_PARTITION} mutants -- "
                      f"halves are too small to measure anything (FASE_7 §8)")
        else:
            loop_mutants = signal_set["mutants"]
            eval_mutants = None
            print("   NOTE: no MUTAP_PARTITION_SEED -- pre-F7 behaviour, B is both seeded and "
                  "scored on the same set (see FASE_7 §1.2)")

        (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")
        ws.reset()
        print(
            f"   {len(signal_set['mutants'])} mutants measured "
            f"({signal_set['total_generated']} generated, {signal_set['total_stillborn']} stillborn)"
        )

        print("-- running the augmentation loop (calls the real model; can take a while) --")
        result = orchestrator.run_loop(
            ws, entry, loop_mutants, mutants_dir, llm, out_dir, SUBJECT, r_max=10
        )

        eval_measurement = None
        if eval_mutants is not None:
            print("-- scoring over the RESERVED evaluation set (never shown to the loop) --")
            eval_measurement = measure_suite.measure_final_suite(
                ws, entry, result.suite_methods, eval_mutants, mutants_dir,
                out_dir / "eval", SUBJECT, filter_invalid=False, imports=result.imports,
            )

    with open(out_dir / "rounds.jsonl", "w", encoding="utf-8") as f:
        for r in result.rounds:
            f.write(json.dumps(r) + "\n")
    (out_dir / "final_suite.java").write_text(result.final_suite_src, encoding="utf-8")
    (out_dir / "loop_result.json").write_text(
        json.dumps(
            {"stop_reason": result.stop_reason,
             # MS over the set the LOOP ran on: the full frozen set pre-F7, or
             # M_signal when partitioned. NOT the reported score in the latter case.
             "loop_ms": result.final_ms,
             "final_ms": result.final_ms,
             "final_partition": result.final_partition,
             # The F7 headline number: scored on mutants B never saw.
             "eval_ms": eval_measurement.ms if eval_measurement else None,
             "partition_seed": int(PARTITION_SEED) if PARTITION_SEED else None},
            indent=2,
        ),
        encoding="utf-8",
    )
    if eval_measurement is not None:
        (out_dir / "measurement.json").write_text(
            json.dumps(eval_measurement.to_json(), indent=2), encoding="utf-8")

    meta = {
        "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "llm_provider": provider, "llm_model": model,
        "partition_seed": int(PARTITION_SEED) if PARTITION_SEED else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    ceiling = _REASONED_CEILINGS.get((SUBJECT, CLASS_NAME, METHOD_NAME))
    ceiling_note = f" (reasoned ceiling for this subject: {ceiling:.4f})" if ceiling is not None else ""
    print("\n== Done ==")
    print(f"   stop_reason = {result.stop_reason}")
    print(f"   rounds      = {len(result.rounds)}")
    if eval_measurement is not None:
        print(f"   loop MS (on M_signal, internal)   = {result.final_ms}")
        print(f"   **MS on the RESERVED eval set**   = {eval_measurement.ms}")
        v = eval_measurement.validity
        print(f"   regression check   = {len(v.invalid_methods)}/{v.n_total} violations")
    else:
        print(f"   final MS    = {result.final_ms}{ceiling_note}")
    print(f"   out         = {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
