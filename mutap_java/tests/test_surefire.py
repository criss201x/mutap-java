#!/usr/bin/env python3
"""Surefire parser tests against hand-crafted synthetic XML (matching the real
report format) -- red/green without needing Maven. The F1 gate later re-checks
the same assertions against the real report produced by `mvn test` (see
gate_f1.py); this file is the fast, container-free first line of defense.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.model import Verdict  # noqa: E402
from mutap_java.surefire import (  # noqa: E402
    _clean_compacted_value,
    extract_error_line,
    extract_expected_actual,
    parse_surefire_report,
)

FIXTURES = Path(__file__).parent / "fixtures" / "surefire"


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- extract_expected_actual: both JUnit message formats ---
    exp, act = extract_expected_actual("expected:<false> but was:<true>")
    check("extract: Object format (no brackets)", (exp, act) == ("false", "true"))

    exp, act = extract_expected_actual("expected:<[abc]> but was:<[abd]>")
    check("extract: ComparisonFailure bracket format", (exp, act) == ("abc", "abd"))

    exp, act = extract_expected_actual("java.lang.AssertionError\n\tat ...")
    check("extract: no pattern present -> (None, None)", (exp, act) == (None, None))

    check("extract: empty text -> (None, None)", extract_expected_actual(None) == (None, None))

    # --- extract_expected_actual: values containing a literal '>' (real MapUtils
    # bug, 2026-07-25 -- a lazy regex truncated at the value's own "->" arrow) ---
    exp, act = extract_expected_actual("expected:<a -> b> but was:<c -> d>")
    check("extract: value containing a literal '>' is not truncated (greedy match)", (exp, act) == ("a -> b", "c -> d"))

    # --- _clean_compacted_value: the three cases JUnit's ComparisonCompactor produces ---
    check("_clean_compacted_value: plain value, no compaction", _clean_compacted_value("false") == "false")
    check("_clean_compacted_value: whole value bracketed -> strip brackets", _clean_compacted_value("[abc]") == "abc")
    check(
        "_clean_compacted_value: PARTIAL compaction (shared prefix, e.g. 'ab[c]') -> untrustworthy, None",
        _clean_compacted_value("ab[c]") is None,
    )
    check(
        "_clean_compacted_value: JUnit's own '...' truncation marker -> untrustworthy, None",
        _clean_compacted_value("{[]one -> 1 , two -> 2 ...") is None,
    )

    # --- real, frozen regression fixture: the exact message that exposed the bug ---
    real_bug_cases = {
        tc.method: tc
        for tc in parse_surefire_report(
            FIXTURES / "real_mapUtils_compacted_truncated.xml", "MapUtilsProbeTest.java"
        )
    }
    check(
        "real MapUtils bug fixture: compacted+truncated ComparisonFailure -> expected/actual both None "
        "(refuses to guess, so decide_action falls back to DISCARD instead of a wrong REWRITE)",
        real_bug_cases["test_round_0_probe_1"].expected is None
        and real_bug_cases["test_round_0_probe_1"].actual is None,
    )
    check(
        "real MapUtils bug fixture: verdict is still ASSERT_FAIL (the failure itself is real)",
        real_bug_cases["test_round_0_probe_1"].verdict == Verdict.ASSERT_FAIL,
    )

    # --- extract_error_line ---
    line = extract_error_line(
        "at com.zappos.json.util.StringsMutapTest.probe_error(StringsMutapTest.java:20)",
        "StringsMutapTest.java",
    )
    check("extract_error_line finds the line in our file", line == 20)
    check(
        "extract_error_line ignores frames in other files",
        extract_error_line("at org.junit.Assert.fail(Assert.java:87)", "StringsMutapTest.java") is None,
    )

    # --- parse_surefire_report: 4-probe fixture ---
    cases = {
        tc.method: tc
        for tc in parse_surefire_report(FIXTURES / "synthetic_4probes.xml", "StringsMutapTest.java")
    }
    check("4probes: exactly 4 testcases parsed", len(cases) == 4)
    check("probe_pass -> PASS", cases["probe_pass"].verdict == Verdict.PASS)
    check(
        "probe_assert_boolean -> ASSERT_FAIL, no expected/actual",
        cases["probe_assert_boolean"].verdict == Verdict.ASSERT_FAIL
        and cases["probe_assert_boolean"].expected is None,
    )
    pav = cases["probe_assert_values"]
    check(
        "probe_assert_values -> ASSERT_FAIL, expected=false actual=true",
        pav.verdict == Verdict.ASSERT_FAIL and pav.expected == "false" and pav.actual == "true",
    )
    check("probe_assert_values error_line == 15", pav.error_line == 15)
    pe = cases["probe_error"]
    check(
        "probe_error -> RUNTIME_ERROR (NPE)",
        pe.verdict == Verdict.RUNTIME_ERROR and pe.failure_type == "java.lang.NullPointerException",
    )
    check("probe_error error_line == 20", pe.error_line == 20)
    check(
        "message is NOT masked (unlike ChatTester's TestINFO)",
        pav.message is not None and "expected" in pav.message,
    )

    # --- parse_surefire_report: ComparisonFailure (String assertEquals) ---
    cf = parse_surefire_report(FIXTURES / "synthetic_comparison_failure.xml", "StringMutapTest.java")[0]
    check(
        "ComparisonFailure: expected/actual extracted through brackets",
        (cf.expected, cf.actual) == ("abc", "abd"),
    )
    check("ComparisonFailure: failure_type is org.junit.ComparisonFailure", cf.failure_type == "org.junit.ComparisonFailure")

    # --- parse_surefire_report: skipped ---
    sk = parse_surefire_report(FIXTURES / "synthetic_skipped.xml", "SkipMutapTest.java")[0]
    check("skipped testcase -> SKIPPED verdict", sk.verdict == Verdict.SKIPPED)

    # --- parse_surefire_report: REAL report frozen from the F1 gate run against
    # the actual Strings.isNumber subject (Zappos), JDK 8 + Surefire 3.2.5 +
    # JUnit4Provider. Regression fixture: if a future Surefire/JDK upgrade changes
    # the report format, this is what breaks first. ---
    real_cases = {
        tc.method: tc
        for tc in parse_surefire_report(FIXTURES / "real_isnumber_4probes.xml", "StringsMutapTest.java")
    }
    check("real report: 4 testcases", len(real_cases) == 4)
    check("real report: probe_pass -> PASS", real_cases["probe_pass"].verdict == Verdict.PASS)
    check(
        "real report: probe_assert_boolean -> ASSERT_FAIL, no values",
        real_cases["probe_assert_boolean"].verdict == Verdict.ASSERT_FAIL
        and real_cases["probe_assert_boolean"].expected is None,
    )
    real_pav = real_cases["probe_assert_values"]
    check(
        "real report: probe_assert_values -> expected=false actual=true",
        real_pav.verdict == Verdict.ASSERT_FAIL and real_pav.expected == "false" and real_pav.actual == "true",
    )
    real_pe = real_cases["probe_error"]
    check(
        "real report: probe_error -> RUNTIME_ERROR (NPE)",
        real_pe.verdict == Verdict.RUNTIME_ERROR and "NullPointerException" in (real_pe.failure_type or ""),
    )
    check(
        "real report: error_line matches our .java source, not JUnit internals",
        real_pe.error_line is not None and real_pe.error_line < 30,  # our shell is a few dozen lines
    )

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_surefire: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
