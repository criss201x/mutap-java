"""Per-mutant verdict aggregation and the swap-measure-reset loop.

D2.2 (FASE_2_MUTANTES.md §2): the measurement loop below is F1's `maven.py` /
`surefire.py` / `sandbox.py` reused unchanged -- swapping the focal class for a
mutant and calling `maven.compile_and_test` is the exact same operation F1 already
verified against the real subject. Nothing about test execution is reimplemented
here; only the swap and the per-mutant verdict aggregation are new.

D2.3: MuTAP runs every assertion inside one `test()` function, so the first
failure decides the verdict by short-circuit. With JUnit's independent @Test
methods, several can fail differently for the same mutant, which MuTAP's design
never has to resolve -- hence the explicit precedence rule below.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from mutap_java import maven
from mutap_java.model import HarnessResult, MutantVerdict, Verdict

if TYPE_CHECKING:
    from mutap_java.sandbox import Workspace


def classify_mutant(result: HarnessResult) -> MutantVerdict:
    """KILLED > PROBLEMATIC > SURVIVED: if any @Test kills the mutant by
    assertion, it counts as killed even if another @Test on the same mutant blew
    up with an unrelated runtime error.
    """
    if result.infra_error is not None:
        return MutantVerdict.PROBLEMATIC
    if not result.compiled:
        # Should not happen once mutation.py's stillborn filter has run; handled
        # defensively rather than assumed away.
        return MutantVerdict.STILLBORN

    verdicts = [tc.verdict for tc in result.testcases]
    if any(v == Verdict.ASSERT_FAIL for v in verdicts):
        return MutantVerdict.KILLED
    if any(v == Verdict.RUNTIME_ERROR for v in verdicts):
        return MutantVerdict.PROBLEMATIC
    return MutantVerdict.SURVIVED


@dataclass
class MutationScoreReport:
    killed: list[str]
    survived: list[str]
    problematic: list[str]
    stillborn: list[str]
    ms: float | None  # None if killed+survived == 0 (nothing measurable)

    def to_json(self) -> dict:
        return {
            "killed": self.killed,
            "survived": self.survived,
            "problematic": self.problematic,
            "stillborn": self.stillborn,
            "ms": self.ms,
        }


def compute_ms(per_mutant: dict[str, MutantVerdict]) -> MutationScoreReport:
    killed = [m for m, v in per_mutant.items() if v == MutantVerdict.KILLED]
    survived = [m for m, v in per_mutant.items() if v == MutantVerdict.SURVIVED]
    problematic = [m for m, v in per_mutant.items() if v == MutantVerdict.PROBLEMATIC]
    stillborn = [m for m, v in per_mutant.items() if v == MutantVerdict.STILLBORN]
    denom = len(killed) + len(survived)
    ms = (len(killed) / denom) if denom > 0 else None
    return MutationScoreReport(killed, survived, problematic, stillborn, ms)


def measure(
    ws: "Workspace",
    mutants_dir: Path,
    signal_set: list[dict],
    focal_path: Path,
    test_class: str,
    out_dir: Path,
    subject: str,
    timeout: int = maven.DEFAULT_TIMEOUT,
) -> dict[str, MutantVerdict]:
    """Swap each signal-set mutant onto `focal_path`, run F1's executor, classify,
    and reset the sandbox before the next one. Mutants marked non-compiling
    (stillborn) in the signal set are skipped -- they never reach measurement.
    """
    per_mutant: dict[str, MutantVerdict] = {}

    for entry in signal_set:
        if not entry.get("compiles", True):
            per_mutant[entry["id"]] = MutantVerdict.STILLBORN
            continue

        mid = entry["id"]
        mutant_src = (mutants_dir / entry["file"]).read_bytes()
        focal_path.write_bytes(mutant_src)

        scen_dir = out_dir / mid
        result = maven.compile_and_test(ws.root, test_class, scen_dir, subject, timeout=timeout)
        verdict = classify_mutant(result)
        per_mutant[mid] = verdict

        (scen_dir / "mutant-verdict.json").write_text(
            json.dumps({"mutant": mid, "verdict": verdict.value, "harness": result.to_json()}, indent=2),
            encoding="utf-8",
        )

        ws.reset()

    return per_mutant
