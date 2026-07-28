#!/usr/bin/env python3
"""F7 gate: the disjoint signal/evaluation partition, end to end against the real
`Strings.isNumber` subject with real Maven, driven by a deterministic scripted
LLM (no real model, no cost).

What it proves, and why it needs a real run rather than unit tests: that when a
partition seed is set, condition B draws every seed from M_signal and NEVER from
the reserved half, and that the number reported for B comes from mutants it was
never shown. Through F6 that was false -- B's seeds were a subset of the mutants
it was scored on (FASE_7 §1.2) -- and it is the defect this whole phase exists to
fix, so it is checked on real artifacts, not on a mock.

Must run inside the container (needs Maven, JDK 8, the ChatTester mount).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import measure_suite, mutation, orchestrator, partition, sandbox, subject
from mutap_java.llm import LoggingLLM, ScriptedLLM

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"
FOCAL_CLASS_FQN = "com.zappos.json.util.Strings"
SEED = 20260727

# Same seed suite gate_f4 uses, so round 0 is a known quantity.
SEED_SUITE = """@Test
public void seed() {
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("-4.5"));
    assertFalse(Strings.isNumber("12.3.4"));
    assertFalse(Strings.isNumber(""));
    assertFalse(Strings.isNumber(null));
}"""

# Any augmented round gets a test that kills nothing new: this gate is about the
# partition's bookkeeping, not about how well a model writes tests.
INERT = """@Test
public void inert() {
    assertTrue(Strings.isNumber("7"));
}"""


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f7-partition-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    llm = LoggingLLM(ScriptedLLM(routes=[], fallback=SEED_SUITE), out_dir / "llm_calls.jsonl")

    print(f"== F7 partition gate: {SUBJECT} :: {CLASS_NAME}.{entry.method_statement} ==")
    print(f"   partition seed: {SEED}")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)
        mutants_dir = out_dir / "mutants"

        raw = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
        deduped = mutation.dedup(raw, mutants_dir)
        ws.commit("baseline before stillborn filter")
        checked = mutation.filter_stillborn(ws, mutants_dir, deduped, focal_path, out_dir)
        signal_set = mutation.build_signal_set(
            SUBJECT, FOCAL_CLASS_FQN, entry.method_statement, checked, mutants_dir)
        ws.reset()

        signal_set = partition.partition_signal_set(signal_set, seed=SEED)
        m_signal = partition.select(signal_set, "signal")
        m_eval = partition.select(signal_set, "eval")
        sig_ids = {m["id"] for m in m_signal}
        eval_ids = {m["id"] for m in m_eval}
        (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")

        n_total = len(signal_set["mutants"])
        check(f"signal set built ({n_total} mutants)", n_total > 0)
        check(f"halves are disjoint ({len(sig_ids)} signal / {len(eval_ids)} eval)",
              not (sig_ids & eval_ids))
        check("halves reconstruct the whole frozen set",
              sig_ids | eval_ids == {m["id"] for m in signal_set["mutants"]})

        balance = partition.describe(signal_set)
        ok_bal = all(abs(balance["signal"].get(op, 0) - balance["eval"].get(op, 0)) <= 1
                     for op in set(balance["signal"]) | set(balance["eval"]))
        check(f"operator mix balanced within 1 across halves ({balance})", ok_bal)

        # ---- B runs on M_signal only ----
        result = orchestrator.run_loop(
            ws, entry, m_signal, mutants_dir, llm, out_dir, SUBJECT, r_max=6)

        seeds_used = [json.loads(json.dumps(r)).get("mutant_used") for r in result.rounds]
        seeds_used = [s for s in seeds_used if s]
        check(f"B consumed at least one seed ({len(seeds_used)} rounds seeded)", bool(seeds_used))

        # THE property this phase exists to establish.
        check(f"every seed B saw came from M_signal (seeds={seeds_used})",
              all(s in sig_ids for s in seeds_used))
        check("NO seed B saw belongs to the reserved evaluation half",
              not any(s in eval_ids for s in seeds_used))

        # ---- the reported score comes from the reserved half ----
        eval_measurement = measure_suite.measure_final_suite(
            ws, entry, result.suite_methods, m_eval, mutants_dir,
            out_dir / "eval", SUBJECT, filter_invalid=False)

        scored_ids = set(eval_measurement.per_mutant)
        check(f"B is scored only on reserved mutants ({len(scored_ids)} of them)",
              scored_ids and scored_ids <= eval_ids)
        check("B is scored on NOTHING it was shown",
              not (scored_ids & set(seeds_used)))
        check(f"reserved-set MS is computed (eval MS={eval_measurement.ms})",
              eval_measurement.ms is not None)

        v = eval_measurement.validity
        check(f"suite still satisfies the regression-oracle invariant ({len(v.invalid_methods)} violations)",
              v.compiled and not v.invalid_methods)

        # ---- reproducibility from the seed ----
        again = partition.partition_signal_set(
            {k: v2 for k, v2 in signal_set.items() if k != "partition"}, seed=SEED)
        check("re-partitioning with the same seed reproduces both halves exactly",
              again["partition"]["signal_ids"] == signal_set["partition"]["signal_ids"]
              and again["partition"]["eval_ids"] == signal_set["partition"]["eval_ids"])

        other = partition.partition_signal_set(
            {k: v2 for k, v2 in signal_set.items() if k != "partition"}, seed=SEED + 1)
        check("a different seed yields a different split",
              other["partition"]["signal_ids"] != signal_set["partition"]["signal_ids"])

    (out_dir / "loop_result.json").write_text(
        json.dumps({"stop_reason": result.stop_reason,
                    "loop_ms": result.final_ms,
                    "eval_ms": eval_measurement.ms,
                    "seeds_used": seeds_used,
                    "partition_seed": SEED}, indent=2), encoding="utf-8")
    (out_dir / "measurement.json").write_text(
        json.dumps(eval_measurement.to_json(), indent=2), encoding="utf-8")

    all_ok = all(ok for _, ok in checks)
    (out_dir / "gate-result.json").write_text(
        json.dumps({"checks": [{"label": l, "ok": ok} for l, ok in checks], "pass": all_ok}, indent=2),
        encoding="utf-8")
    print(f"\nGATE-F7-PARTITION {'PASS' if all_ok else 'FAIL'} "
          f"({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
