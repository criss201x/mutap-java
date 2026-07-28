"""Post-hoc measurement shared by conditions A and C (FASE_6_ABLACION_ABC.md §4).

The frozen signal set is the MEASURING INSTRUMENT for all three conditions, and a
strengthening signal only in B. A and C never receive it -- for C that is
guaranteed by construction, since neither `critic_agent` nor `critic_loop`
imports anything mutation-related. Scoring therefore happens here, after the
suite is final, over mutants the condition never saw.

Also implements D6.3, the regression-oracle filter that makes condition A
interpretable: `classify_mutant` counts any assertion failure as a kill, so a
factually wrong assertion (exactly the kind behavior repair fixes in B and C --
the real model wrote `assertFalse(isNumber("-"))` unprompted in B) would fail
against the pristine PUT and against nearly every mutant, inflating A's score
with spurious kills. So the suite is first run against the pristine PUT, methods
that fail there are dropped, and the violation rate is reported as a
first-class metric: it quantifies precisely what behavior repair contributes.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from mutap_java import maven, mutation, mutation_score, shell, subject
from mutap_java.model import Verdict

if TYPE_CHECKING:
    from mutap_java.sandbox import Workspace
    from mutap_java.subject import FocalMethodEntry


def scoring_mutants(signal_set: dict, partition_seed: "str | None") -> list:
    """The mutants a condition is SCORED on.

    With a seed, that is the reserved evaluation half and nothing else (F7 D7.5);
    the signal set passed in is partitioned in place by the caller. Without one,
    the whole frozen set, which is the pre-F7 behaviour kept so F5/F6 runs stay
    reproducible. A and C never see M_signal either way -- they have no use for
    it -- but they must be scored on exactly the same half as B for the three to
    be comparable.
    """
    from mutap_java import partition as _partition

    if partition_seed:
        return _partition.select(signal_set, "eval")
    return signal_set["mutants"]


def build_frozen_signal_set(
    ws: "Workspace",
    entry: "FocalMethodEntry",
    focal_path: Path,
    subject_name: str,
    focal_fqn: str,
    out_dir: Path,
) -> dict:
    """Regenerate the same frozen signal set B used, with the same deterministic
    mutator and the same stillborn filter -- so A, B and C are scored on the same
    instrument. Must be called with the sandbox's focal file pristine; leaves it
    pristine (`ws.reset()`)."""
    mutants_dir = out_dir / "mutants"
    raw = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
    deduped = mutation.dedup(raw, mutants_dir)
    ws.commit("baseline before stillborn filter")
    checked = mutation.filter_stillborn(ws, mutants_dir, deduped, focal_path, out_dir)
    signal_set = mutation.build_signal_set(
        subject_name, focal_fqn, entry.method_statement, checked, mutants_dir
    )
    (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")
    ws.reset()
    return signal_set


@dataclass
class ValidityReport:
    """Outcome of running a suite against the PRISTINE focal method."""

    compiled: bool
    valid_methods: list  # @Test method names that PASS against the pristine PUT
    invalid_methods: list  # names that fail/error -- they violate the invariant
    infra_error: "str | None" = None

    @property
    def n_total(self) -> int:
        return len(self.valid_methods) + len(self.invalid_methods)

    @property
    def violation_rate(self) -> "float | None":
        return (len(self.invalid_methods) / self.n_total) if self.n_total else None

    def to_json(self) -> dict:
        return {
            "compiled": self.compiled,
            "valid_methods": self.valid_methods,
            "invalid_methods": self.invalid_methods,
            "violation_rate": self.violation_rate,
            "infra_error": self.infra_error,
        }


def check_regression_invariant(
    ws: "Workspace",
    entry: "FocalMethodEntry",
    suite_methods: list,
    out_dir: Path,
    subject_name: str,
    imports: "str | None" = None,
) -> ValidityReport:
    """Run the suite against the pristine (unmutated) focal method. Every @Test
    that does not PASS violates the regression-oracle invariant.

    In B and C this is a verification (behavior repair should already guarantee
    it); in A it is the filter that makes the measurement meaningful.
    """
    suite_class = shell.test_class_name(entry.class_name)
    rendered = shell.render_shell(entry.package_name, suite_class,
                                  entry.test_import if imports is None else imports)
    path = subject.test_source_path(ws.root, entry.package_name, suite_class)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(shell.inject(rendered, "\n\n".join(suite_methods)), encoding="utf-8")

    result = maven.compile_and_test(ws.root, suite_class, out_dir, subject_name)

    if result.infra_error is not None or not result.compiled:
        return ValidityReport(
            compiled=result.compiled, valid_methods=[], invalid_methods=[],
            infra_error=result.infra_error or "suite did not compile",
        )

    valid = [tc.method for tc in result.testcases if tc.verdict == Verdict.PASS]
    invalid = [tc.method for tc in result.testcases if tc.verdict != Verdict.PASS]
    return ValidityReport(compiled=True, valid_methods=valid, invalid_methods=invalid)


def select_valid_methods(suite_methods: list, report: ValidityReport) -> list:
    """Keep only the @Test methods that passed against the pristine PUT, matching
    by declared method name (the suite writer emits one @Test per entry)."""
    kept = []
    for src in suite_methods:
        name = _method_name(src)
        if name is None or name in report.valid_methods:
            kept.append(src)
    return kept


def _method_name(method_src: str) -> "str | None":
    import re

    m = re.search(r"public\s+void\s+(\w+)\s*\(", method_src)
    return m.group(1) if m else None


@dataclass
class SuiteMeasurement:
    ms: "float | None"
    per_mutant: dict
    validity: ValidityReport
    ms_unfiltered: "float | None" = None  # reported for transparency, NOT interpretable

    def to_json(self) -> dict:
        return {
            "ms": self.ms,
            "ms_unfiltered": self.ms_unfiltered,
            "per_mutant": {k: v.value for k, v in self.per_mutant.items()},
            "validity": self.validity.to_json(),
        }


def measure_final_suite(
    ws: "Workspace",
    entry: "FocalMethodEntry",
    suite_methods: list,
    signal_mutants: list,
    mutants_dir: Path,
    out_dir: Path,
    subject_name: str,
    filter_invalid: bool,
    imports: "str | None" = None,
) -> SuiteMeasurement:
    """Full post-hoc scoring: validity check, optional filtering (A), then the
    mutation score over the frozen signal set.

    `filter_invalid=True` for condition A (D6.3). For B/C it is False: behavior
    repair already guarantees the invariant, and the check runs anyway so a
    violation would surface as evidence instead of being filtered away silently.
    """
    focal_path = subject.focal_source_path(ws.root, entry.package_name, entry.class_name)
    suite_class = shell.test_class_name(entry.class_name)

    validity = check_regression_invariant(
        ws, entry, suite_methods, out_dir / "validity", subject_name, imports=imports
    )
    ws.reset()

    if not validity.compiled:
        # Nothing measurable: scoring a suite that does not compile would mark
        # every mutant PROBLEMATIC and report a number that looks like a result.
        return SuiteMeasurement(ms=None, per_mutant={}, validity=validity)

    ms_unfiltered = None
    measured_methods = suite_methods
    if filter_invalid and validity.invalid_methods:
        # Score the unfiltered suite too, purely so the inflation is visible in
        # the artifacts rather than being an unverifiable claim in the report.
        raw = _score(ws, entry, suite_methods, signal_mutants, mutants_dir,
                     out_dir / "unfiltered", subject_name, focal_path, suite_class, imports)
        ms_unfiltered = mutation_score.compute_ms(raw).ms
        measured_methods = select_valid_methods(suite_methods, validity)

    if not measured_methods:
        return SuiteMeasurement(ms=None, per_mutant={}, validity=validity, ms_unfiltered=ms_unfiltered)

    per_mutant = _score(ws, entry, measured_methods, signal_mutants, mutants_dir,
                        out_dir / "measure", subject_name, focal_path, suite_class, imports)
    report = mutation_score.compute_ms(per_mutant)
    (out_dir / "mutation_score.json").write_text(json.dumps(report.to_json(), indent=2), encoding="utf-8")
    return SuiteMeasurement(
        ms=report.ms, per_mutant=per_mutant, validity=validity, ms_unfiltered=ms_unfiltered
    )


def _score(ws, entry, methods, signal_mutants, mutants_dir, out_dir, subject_name,
           focal_path, suite_class, imports=None) -> dict:
    rendered = shell.render_shell(entry.package_name, suite_class,
                                  entry.test_import if imports is None else imports)
    path = subject.test_source_path(ws.root, entry.package_name, suite_class)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(shell.inject(rendered, "\n\n".join(methods)), encoding="utf-8")
    ws.commit("suite under measurement")

    per_mutant = mutation_score.measure(
        ws, mutants_dir, signal_mutants, focal_path, suite_class, out_dir, subject_name
    )
    ws.reset()
    return per_mutant
