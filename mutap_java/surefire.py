"""Surefire XML report parser.

Behavioral reference: ChatTester's `TestINFO.TetsINFO_deal`
(ChatTester/ExperimentCode/Deal/Compile_Test_INFO.py) -- same 3-way verdict per
<testcase> (pass / <failure> / <error>) and the same stack-trace line lookup.
Reimplemented rather than imported: see FASE_1_ARNES.md §2 (decision D1) for why.

One deliberate behavioral difference from ChatTester: this parser does NOT mask
assertion values. ChatTester hides `expected`/`actual` on purpose (to force the
LLM to reason from intent instead of copying the observed value); MuTAP's
behavior repair needs exactly the opposite -- the real expected/actual to rewrite
divergent assertions against the focal method's true output (regression oracle,
not intent oracle). See PLAN_MIGRACION §6.1.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from mutap_java.model import TestCaseResult, Verdict

# Matches both JUnit's Object-comparison format ("expected:<false> but was:<true>")
# and ComparisonFailure's bracketed String-diff format ("expected:<[a]> but was:<[b]>").
_EXPECTED_ACTUAL_RE = re.compile(
    r"expected:<\[?(?P<exp>.*?)\]?> but was:<\[?(?P<act>.*?)\]?>", re.DOTALL
)


def extract_expected_actual(text: str | None) -> tuple[str | None, str | None]:
    if not text:
        return None, None
    m = _EXPECTED_ACTUAL_RE.search(text)
    if not m:
        return None, None
    return m.group("exp"), m.group("act")


def extract_error_line(stack_trace: str | None, test_file_name: str) -> int | None:
    """First stack frame pointing into OUR generated test file, e.g.
    '...at com.zappos.json.util.StringsMutapTest.probe_error(StringsMutapTest.java:20)'.
    """
    if not stack_trace:
        return None
    pattern = re.compile(re.escape(test_file_name) + r":(\d+)\)")
    m = pattern.search(stack_trace)
    return int(m.group(1)) if m else None


def parse_surefire_report(xml_path: Path, test_file_name: str) -> list[TestCaseResult]:
    """Parse a Surefire `TEST-*.xml` report into one TestCaseResult per <testcase>.

    `test_file_name` is the basename of the injected test's .java file (e.g.
    "StringsMutapTest.java"), used to locate the failing line in the stack trace.
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()

    results: list[TestCaseResult] = []
    for tc in root.iter("testcase"):
        name = tc.get("name", "")

        failure = tc.find("failure")
        error = tc.find("error")
        skipped = tc.find("skipped")

        if failure is not None:
            verdict, node = Verdict.ASSERT_FAIL, failure
        elif error is not None:
            verdict, node = Verdict.RUNTIME_ERROR, error
        elif skipped is not None:
            verdict, node = Verdict.SKIPPED, skipped
        else:
            results.append(TestCaseResult(method=name, verdict=Verdict.PASS))
            continue

        failure_type = node.get("type")
        stack_trace = (node.text or "").strip() or None
        message = stack_trace if stack_trace else node.get("message")
        expected, actual = extract_expected_actual(stack_trace)
        error_line = extract_error_line(stack_trace, test_file_name)

        results.append(
            TestCaseResult(
                method=name,
                verdict=verdict,
                failure_type=failure_type,
                message=message,
                expected=expected,
                actual=actual,
                error_line=error_line,
            )
        )

    return results
