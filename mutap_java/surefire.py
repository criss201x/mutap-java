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
# and ComparisonFailure's compacted String-diff format ("expected:<[a]> but was:<[b]>",
# or, with a shared prefix/suffix, "expected:<ab[c]> but was:<ab[d]>"). GREEDY (not
# lazy): a lazy match breaks the moment the compared VALUE ITSELF contains a literal
# '>' -- confirmed with a real F5 run against MapUtils.toString, whose own output
# format uses "->" arrows, so a lazy match truncated at the first arrow instead of
# the true closing '>'. Greedy matching anchors on the LAST '> but was:<' / final '>'
# in the message instead, which is correct since those literals appear exactly once.
_EXPECTED_ACTUAL_RE = re.compile(
    r"expected:<(?P<exp>.*)> but was:<(?P<act>.*)>", re.DOTALL
)


def _clean_compacted_value(raw: str) -> str | None:
    """Undo JUnit's ComparisonCompactor formatting, or signal that the message
    can't be trusted.

    JUnit only shows the full value when there's nothing to compact (short/very
    different strings, e.g. "false"/"true"). Once expected and actual share a
    long enough prefix/suffix, JUnit brackets ONLY the differing middle
    (`ab[c]`) and, if the shared context is long, truncates it with a literal
    "..." -- at that point the message no longer contains the true full value at
    all, no regex can recover it (see docs/INFORME_ANALISIS_MuTAP.md §6 / the
    "v2: println-capture" fallback anticipated back in F3's plan, D3.4). We
    refuse to guess: a "..." anywhere, or a '[' / ']' that isn't a single pair
    wrapping the WHOLE value, means "untrustworthy" -> return None, which
    decide_action already treats as "not reparable" -> DISCARD instead of
    inserting a wrong literal. Confirmed empirically 2026-07-25: without this
    guard, a real 14b run produced a REWRITE that failed against the pristine
    PUT, violating the regression-oracle invariant the whole mechanism rests on.
    """
    if "..." in raw:
        return None
    if raw.startswith("[") and raw.endswith("]") and raw.count("[") == 1 and raw.count("]") == 1:
        return raw[1:-1]
    if "[" in raw or "]" in raw:
        return None
    return raw


def extract_expected_actual(text: str | None) -> tuple[str | None, str | None]:
    if not text:
        return None, None
    m = _EXPECTED_ACTUAL_RE.search(text)
    if not m:
        return None, None
    exp = _clean_compacted_value(m.group("exp"))
    act = _clean_compacted_value(m.group("act"))
    if exp is None or act is None:
        return None, None
    return exp, act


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
