#!/usr/bin/env python3
"""Phase-4 Gate: the full augmentation loop (Algorithm 1) over Strings.isNumber,
driven by a deterministic ScriptedLLM -- no real model. Verifies verification
patterns 2 (surviving mutants get injected into the next prompt) and 3 (rounds
strengthen the suite monotonically). Predicted trajectory and the four killer
inputs are reasoned from the source; see FASE_4_BUCLE.md §3/§7/§8.

The real-LLM run comes later (D4.1) -- this gate proves the machinery is correct
so that, once a model is wired, the only variable that changes is test quality.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import mutation, orchestrator, sandbox, subject
from mutap_java.llm import LoggingLLM, ScriptedLLM

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"
FOCAL_CLASS_FQN = "com.zappos.json.util.Strings"

# Round 0 (no route matches the initial prompt) -> the seed suite: the same five
# assertions as the FixtureLLM's isNumber.java, so round 0 reproduces F2's MS.
SEED = """@Test
public void seed() {
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("-4.5"));
    assertFalse(Strings.isNumber("12.3.4"));
    assertFalse(Strings.isNumber(""));
    assertFalse(Strings.isNumber(null));
}"""

# Keyed by each mutant's mutated text (appears verbatim in that round's augmented
# prompt). Four killers pass on the original and fail on the mutant; three
# equivalents get a deliberately redundant test that kills nothing -- exercising
# the "this survivor didn't help" path (~27% of survivors, per the paper).
KILLER = "@Test public void kill() {{ assertFalse(Strings.isNumber({0})); }}"
REDUNDANT = '@Test public void redundant() { assertTrue(Strings.isNumber("7")); }'

ROUTES = [
    ("s.charAt(0) < '-'", KILLER.format('".5"')),     # m014
    ("s.charAt(0) > '-'", KILLER.format('"+123"')),   # m016
    ("c <= '.'", KILLER.format('"1-2"')),             # m025
    ("c >= '.'", KILLER.format('"1a2"')),             # m027
    ("s.length() <= 0", REDUNDANT),                   # m009 (equivalent)
    ("i != s.length()", REDUNDANT),                   # m019 (equivalent)
    ("decimal >= 1", REDUNDANT),                       # m032 (equivalent)
]

KILLABLE = {"m014", "m016", "m025", "m027"}
EQUIVALENT = {"m009", "m019", "m032"}


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f4-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    llm = LoggingLLM(ScriptedLLM(routes=ROUTES, fallback=SEED), out_dir / "llm_calls.jsonl")
    print(f"== Gate F4: {SUBJECT} :: {CLASS_NAME}.{entry.method_statement} ==")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)

        # Freeze the signal set (same as F2), then seed the loop's baseline test.
        print("-- generating + freezing signal set --")
        mutants_dir = out_dir / "mutants"
        raw = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
        deduped = mutation.dedup(raw, mutants_dir)
        ws.commit("baseline before stillborn filter")
        checked = mutation.filter_stillborn(ws, mutants_dir, deduped, focal_path, out_dir)
        signal_set = mutation.build_signal_set(SUBJECT, FOCAL_CLASS_FQN, entry.method_statement, checked, mutants_dir)
        (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")
        ws.reset()

        print("-- running the augmentation loop --")
        result = orchestrator.run_loop(
            ws, entry, signal_set["mutants"], mutants_dir, llm, out_dir, SUBJECT, r_max=10
        )

    with open(out_dir / "rounds.jsonl", "w", encoding="utf-8") as f:
        for r in result.rounds:
            f.write(json.dumps(r) + "\n")
    (out_dir / "final_suite.java").write_text(result.final_suite_src, encoding="utf-8")
    (out_dir / "loop_result.json").write_text(
        json.dumps({"stop_reason": result.stop_reason, "final_ms": result.final_ms,
                    "final_partition": result.final_partition}, indent=2), encoding="utf-8")

    rounds = result.rounds
    ms_series = [r["ms"] for r in rounds]
    killed_series = [r["killed"] for r in rounds]

    # #1: round 0 reproduces F2's MS
    check(f"round 0 reproduces F2 MS=0.7407 (got {ms_series[0]})", abs(ms_series[0] - 0.7407407407407407) < 1e-9)

    # #2: pattern 2 -- each augmentation round seeds from a prior survivor, and the
    # mutant's mutated source appears in that round's persisted prompt.
    pattern2_ok = True
    for r in rounds[1:]:
        mid = r["mutant_used"]
        prev = next(pr for pr in rounds if pr["round"] == r["round"] - 1)
        prompt = (out_dir / f"round_{r['round']}" / "prompt.txt").read_text(encoding="utf-8")
        mutant = next(m for m in signal_set["mutants"] if m["id"] == mid)
        if mid not in prev["survived"] or mutant["mutated_method_src"] not in prompt:
            pattern2_ok = False
    check("pattern 2: each round seeds from a prior survivor, injected into its prompt", pattern2_ok)

    # #3: no mutant used twice
    used = [r["mutant_used"] for r in rounds if r["mutant_used"] is not None]
    check("no mutant used twice as a seed", len(used) == len(set(used)))

    # #4 & #5: pattern 3 -- MS non-decreasing with a strict increase, killed sets nested
    check("pattern 3: MS non-decreasing with >=1 strict increase",
          orchestrator.is_monotonic_nondecreasing(ms_series) and orchestrator.has_strict_increase(ms_series))
    check("pattern 3 (strong): killed(i) superset of killed(i-1)", orchestrator.killed_sets_are_nested(killed_series))

    # #6: the four killable end killed, the three equivalents end survived
    final_killed = set(result.final_partition["killed"])
    final_survived = set(result.final_partition["survived"])
    check("all four killable mutants end KILLED", KILLABLE.issubset(final_killed))
    check("all three equivalent mutants end SURVIVED", EQUIVALENT.issubset(final_survived))

    # #7: final MS = 24/27, stopped by survivor exhaustion (not R_max, not MS=100%)
    check(f"final MS = 24/27 = 0.8889 (got {result.final_ms})", abs(result.final_ms - 24 / 27) < 1e-9)
    check("stopped by survivor exhaustion (NO_UNUSED_SURVIVORS)", result.stop_reason == "NO_UNUSED_SURVIVORS")

    # #8: the incremental partition matches the full final re-measure (validates §5.3)
    last = rounds[-1]
    check("incremental partition == full final re-measure (monotonicity validated)",
          set(last["killed"]) == final_killed and set(last["survived"]) == final_survived)

    meta = {"subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat(), "hostname": os.environ.get("HOSTNAME", "?")}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    all_ok = all(ok for _, ok in checks)
    (out_dir / "gate-result.json").write_text(
        json.dumps({"checks": [{"label": l, "ok": ok} for l, ok in checks], "pass": all_ok}, indent=2),
        encoding="utf-8")
    print(f"\nGATE-F4 {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
