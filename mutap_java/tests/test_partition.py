#!/usr/bin/env python3
"""The signal/evaluation partition (F7 D7.4/D7.5): disjointness, stratum balance,
reproducibility from the seed, and the refusal to silently fall back to the full
set. Host-only, no Maven (FASE_7_ESCALA_Y_PARTICION.md §6)."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java import partition  # noqa: E402


def make_mutants(spec: list[tuple]) -> list:
    """spec: [(operator, line, n), ...] -> flat mutant entries with unique ids."""
    out, i = [], 0
    for op, line, n in spec:
        for _ in range(n):
            i += 1
            out.append({"id": f"m{i:03d}", "operator": op, "line": line,
                        "mutated": f"{op}@{line}#{i}"})
    return out


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # Shaped like isNumber's real signal set: several operators over several lines.
    mutants = make_mutants([
        ("ROR", 112, 6), ("ROR", 113, 5), ("ROR", 116, 5), ("ROR", 119, 6),
        ("LCR", 112, 2), ("COD", 113, 1), ("INC", 116, 2), ("ROR", 120, 4),
    ])
    check("fixture has 31 mutants like the real isNumber set", len(mutants) == 31)

    sig, ev = partition.partition(mutants, seed=1234)

    # --- the two properties the whole design rests on ---
    sig_ids, ev_ids = {m["id"] for m in sig}, {m["id"] for m in ev}
    check("partition is DISJOINT (no mutant is both signal and evaluation)",
          not (sig_ids & ev_ids))
    check("partition is EXHAUSTIVE (every mutant lands on exactly one side)",
          sig_ids | ev_ids == {m["id"] for m in mutants})
    check("neither half is empty", bool(sig_ids) and bool(ev_ids))

    # --- stratification: comparable operator mix on both sides ---
    sc, ec = Counter(m["operator"] for m in sig), Counter(m["operator"] for m in ev)
    ok_ops = all(abs(sc[o] - ec[o]) <= 1 for o in set(sc) | set(ec))
    check(f"operator mix is balanced within 1 (signal={dict(sc)} eval={dict(ec)})", ok_ops)

    sl, el = Counter(m["line"] for m in sig), Counter(m["line"] for m in ev)
    ok_lines = all(abs(sl[l] - el[l]) <= 1 for l in set(sl) | set(el))
    check(f"line coverage is balanced within 1 (signal={dict(sl)} eval={dict(el)})", ok_lines)
    check("both halves touch every mutated line (no branch lands wholly on one side)",
          set(sl) == set(el) == {112, 113, 116, 119, 120})

    # --- reproducibility ---
    s2, e2 = partition.partition(mutants, seed=1234)
    check("same seed reproduces the same partition exactly",
          [m["id"] for m in s2] == [m["id"] for m in sig]
          and [m["id"] for m in e2] == [m["id"] for m in ev])
    s3, _ = partition.partition(mutants, seed=999)
    check("a different seed gives a different split (not a constant function)",
          {m["id"] for m in s3} != sig_ids)

    # --- the leftover of odd strata must not always favour one side ---
    odd = make_mutants([("ROR", i, 1) for i in range(1, 21)])  # 20 strata of size 1
    s_odd, e_odd = partition.partition(odd, seed=7)
    check(f"20 single-mutant strata split ~evenly, not all to one side "
          f"(signal={len(s_odd)} eval={len(e_odd)})",
          abs(len(s_odd) - len(e_odd)) <= 1)

    # --- eval_fraction ---
    s_q, e_q = partition.partition(mutants, seed=1, eval_fraction=0.25)
    check(f"eval_fraction=0.25 reserves roughly a quarter (eval={len(e_q)}/31)",
          5 <= len(e_q) <= 11 and len(s_q) + len(e_q) == 31)
    for bad in (0.0, 1.0, -0.5, 2.0):
        try:
            partition.partition(mutants, seed=1, eval_fraction=bad)
            ok = False
        except ValueError:
            ok = True
        check(f"eval_fraction={bad} is rejected", ok)

    # --- signal-set integration ---
    ss = {"subject": "X", "mutants": mutants, "total_generated": 35, "total_stillborn": 4}
    out = partition.partition_signal_set(ss, seed=42)
    check("original signal set is not mutated", "partition" not in ss)
    check("the full frozen mutant list is preserved untouched",
          out["mutants"] == mutants)
    check("partition records its seed for auditability", out["partition"]["seed"] == 42)
    check("counts add up to the full set",
          out["partition"]["n_signal"] + out["partition"]["n_eval"] == 31)
    check("31 mutants is above the partitionable threshold",
          out["partition"]["partitionable"] is True)
    small = partition.partition_signal_set({"mutants": make_mutants([("ROR", 1, 4)])}, seed=1)
    check("a 4-mutant method is flagged as NOT partitionable (F7 §8)",
          small["partition"]["partitionable"] is False)

    # --- select() ---
    got_sig = partition.select(out, "signal")
    got_ev = partition.select(out, "eval")
    check("select returns disjoint halves that reconstruct the whole set",
          {m["id"] for m in got_sig} | {m["id"] for m in got_ev} == {m["id"] for m in mutants}
          and not ({m["id"] for m in got_sig} & {m["id"] for m in got_ev}))
    check("select preserves frozen-set order",
          [m["id"] for m in got_sig] == [m["id"] for m in mutants if m in got_sig])
    try:
        partition.select(out, "both")
        ok = False
    except ValueError:
        ok = True
    check("select rejects an unknown half", ok)

    # THE guard: an unpartitioned set must raise, never fall back to the full set.
    try:
        partition.select({"mutants": mutants}, "eval")
        ok = False
    except ValueError:
        ok = True
    check("select REFUSES an unpartitioned set instead of scoring on everything", ok)

    # --- describe(), the balance evidence persisted per run ---
    d = partition.describe(out)
    check("describe reports per-operator counts for both halves",
          set(d) == {"signal", "eval"} and sum(d["signal"].values()) + sum(d["eval"].values()) == 31)

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    print(f"test_partition: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
