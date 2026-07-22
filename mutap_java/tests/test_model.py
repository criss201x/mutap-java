#!/usr/bin/env python3
"""Sanity checks for the shared result types (model.py). Stdlib only."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.model import HarnessResult, TestCaseResult, Verdict  # noqa: E402


def main() -> int:
    checks: list[tuple[str, bool]] = []

    tc = TestCaseResult(method="probe_pass", verdict=Verdict.PASS)
    checks.append(("PASS testcase serializes with verdict='PASS' string", tc.to_json()["verdict"] == "PASS"))
    checks.append(("PASS testcase has no expected/actual", tc.to_json()["expected"] is None))

    tc2 = TestCaseResult(
        method="probe_assert_values", verdict=Verdict.ASSERT_FAIL,
        failure_type="java.lang.AssertionError", expected="false", actual="true", error_line=15,
    )
    result = HarnessResult(
        subject="Zappos_zappos-json", test_class="StringsMutapTest",
        compiled=True, compile_log=Path("/tmp/compile.log"), testcases=[tc, tc2],
    )
    checks.append(("verdict_of finds an existing method", result.verdict_of("probe_assert_values") == Verdict.ASSERT_FAIL))
    checks.append(("verdict_of returns None for unknown method", result.verdict_of("nope") is None))
    checks.append(("case() returns the matching TestCaseResult", result.case("probe_assert_values") is tc2))

    j = result.to_json()
    checks.append(("HarnessResult.to_json has 2 testcases", len(j["testcases"]) == 2))
    checks.append(("HarnessResult.to_json compile_log is a string", isinstance(j["compile_log"], str)))

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_model: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
