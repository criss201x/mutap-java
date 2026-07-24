"""Result types shared across the harness (JSON-serializable via to_json()).

This is the contract between maven.py/surefire.py (F1) and everything F2-F4 build
on top: mutant kill/survive (F2), assertion repair/discard (F3), and per-round
evidence (F4) all key off Verdict and TestCaseResult.expected/actual. See
FASE_1_ARNES.md §3.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Verdict(str, Enum):
    """A single JUnit testcase's outcome, as read from the Surefire XML report."""

    PASS = "PASS"
    ASSERT_FAIL = "ASSERT_FAIL"  # <failure> -- the assertion itself did not hold
    RUNTIME_ERROR = "RUNTIME_ERROR"  # <error> -- anything else that blew up the test
    SKIPPED = "SKIPPED"  # <skipped> -- not expected in this study; reported as anomaly


class MutantVerdict(str, Enum):
    """A whole mutant's fate against the current suite (F2). One HarnessResult --
    several @Test methods -- aggregates to exactly one of these, per the
    precedence rule in FASE_2_MUTANTES.md D2.3 (KILLED > PROBLEMATIC > SURVIVED).
    STILLBORN is decided earlier, at generation time (F2 §4): a mutant that never
    compiled never reaches the measurement loop at all.
    """

    KILLED = "KILLED"  # some @Test failed by assertion -- the suite caught it
    SURVIVED = "SURVIVED"  # every @Test passed -- the suite missed it
    PROBLEMATIC = "PROBLEMATIC"  # infra_error, or only RUNTIME_ERROR (no clean assertion signal)
    STILLBORN = "STILLBORN"  # discarded before measurement: didn't compile


class RepairAction(str, Enum):
    """What behavior repair (F3) does to one assertion, decided from its probe's
    verdict against the ORIGINAL (unmutated) focal method -- see
    FASE_3_REPARACION.md §4. MuTAP's IntendedBehaviorFixer treats the PUT as the
    specification: a divergent value gets rewritten to match it, not discarded;
    only assertions that can't be evaluated cleanly are dropped.
    """

    KEEP = "KEEP"  # the probe passed: the assertion already matches the PUT
    FLIP = "FLIP"  # assertTrue/assertFalse failed: swap the call
    REWRITE = "REWRITE"  # assertEquals failed: replace the expected literal with the real value
    DISCARD = "DISCARD"  # unreparable: OTHER-kind failure, runtime error, or infra failure


@dataclass
class TestCaseResult:
    method: str
    verdict: Verdict
    failure_type: str | None = None  # exception class, e.g. "java.lang.AssertionError"
    message: str | None = None  # full JUnit message, UNMASKED (plan §6.1: needed by behavior repair)
    expected: str | None = None  # extracted from "expected:<X> but was:<Y>"
    actual: str | None = None
    error_line: int | None = None  # line in OUR generated test file

    def to_json(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "verdict": self.verdict.value,
            "failure_type": self.failure_type,
            "message": self.message,
            "expected": self.expected,
            "actual": self.actual,
            "error_line": self.error_line,
        }


@dataclass
class HarnessResult:
    subject: str
    test_class: str
    compiled: bool
    compile_log: Path
    test_log: Path | None = None
    testcases: list[TestCaseResult] = field(default_factory=list)
    infra_error: str | None = None  # e.g. "timeout", "no surefire report" -- distinct
    # from a scientific verdict: infrastructure noise, not a test/compile outcome

    def to_json(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "test_class": self.test_class,
            "compiled": self.compiled,
            "compile_log": str(self.compile_log),
            "test_log": str(self.test_log) if self.test_log else None,
            "testcases": [tc.to_json() for tc in self.testcases],
            "infra_error": self.infra_error,
        }

    def verdict_of(self, method: str) -> Verdict | None:
        for tc in self.testcases:
            if tc.method == method:
                return tc.verdict
        return None

    def case(self, method: str) -> TestCaseResult | None:
        for tc in self.testcases:
            if tc.method == method:
                return tc
        return None
