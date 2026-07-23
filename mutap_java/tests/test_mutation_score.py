#!/usr/bin/env python3
"""classify_mutant / compute_ms tested against synthetic HarnessResults -- red/green
without Maven (compuerta 7a in FASE_2_MUTANTES.md). Every branch of the D2.3
precedence rule (KILLED > PROBLEMATIC > SURVIVED) is covered explicitly."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.model import HarnessResult, MutantVerdict, TestCaseResult, Verdict  # noqa: E402
from mutap_java.mutation_score import classify_mutant, compute_ms  # noqa: E402


def _result(testcases=None, infra_error=None, compiled=True) -> HarnessResult:
    return HarnessResult(
        subject="Zappos_zappos-json", test_class="StringsMutapTest",
        compiled=compiled, compile_log=Path("/tmp/c.log"),
        testcases=testcases or [], infra_error=infra_error,
    )


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- SURVIVED: every @Test passes ---
    r = _result([TestCaseResult("t1", Verdict.PASS), TestCaseResult("t2", Verdict.PASS)])
    check("all PASS -> SURVIVED", classify_mutant(r) == MutantVerdict.SURVIVED)

    # --- KILLED: at least one assertion failure ---
    r = _result([TestCaseResult("t1", Verdict.PASS), TestCaseResult("t2", Verdict.ASSERT_FAIL)])
    check("one ASSERT_FAIL -> KILLED", classify_mutant(r) == MutantVerdict.KILLED)

    # --- PROBLEMATIC: only runtime errors, no clean assertion signal ---
    r = _result([TestCaseResult("t1", Verdict.PASS), TestCaseResult("t2", Verdict.RUNTIME_ERROR)])
    check("only RUNTIME_ERROR (no ASSERT_FAIL) -> PROBLEMATIC", classify_mutant(r) == MutantVerdict.PROBLEMATIC)

    # --- precedence: KILLED wins over RUNTIME_ERROR on a different testcase ---
    r = _result([TestCaseResult("t1", Verdict.ASSERT_FAIL), TestCaseResult("t2", Verdict.RUNTIME_ERROR)])
    check(
        "ASSERT_FAIL + RUNTIME_ERROR together -> KILLED (precedence)",
        classify_mutant(r) == MutantVerdict.KILLED,
    )

    # --- infra_error always wins, regardless of testcases ---
    r = _result([TestCaseResult("t1", Verdict.ASSERT_FAIL)], infra_error="timeout")
    check("infra_error (timeout) -> PROBLEMATIC even with an ASSERT_FAIL present", classify_mutant(r) == MutantVerdict.PROBLEMATIC)

    # --- defensive: non-compiling result (shouldn't reach here post-filter) ---
    r = _result([], compiled=False)
    check("compiled=False -> STILLBORN (defensive)", classify_mutant(r) == MutantVerdict.STILLBORN)

    # --- compute_ms ---
    per_mutant = {
        "m1": MutantVerdict.KILLED, "m2": MutantVerdict.KILLED,
        "m3": MutantVerdict.SURVIVED,
        "m4": MutantVerdict.PROBLEMATIC,
        "m5": MutantVerdict.STILLBORN,
    }
    report = compute_ms(per_mutant)
    check("MS excludes problematic+stillborn from denominator", report.ms == 2 / 3)
    check("killed list has 2 entries", len(report.killed) == 2)
    check("problematic list has 1 entry", report.problematic == ["m4"])
    check("stillborn list has 1 entry", report.stillborn == ["m5"])

    empty_report = compute_ms({"m1": MutantVerdict.PROBLEMATIC})
    check("MS is None when killed+survived == 0", empty_report.ms is None)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_mutation_score: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
