"""Intended Behavior Repair: turns a raw test method into a regression oracle by
running each assertion in isolation against the ORIGINAL (unmutated) focal
method, then repairing or discarding it based on the real verdict.

Behavioral reference: MuTAP's IntendedBehaviorFixer
(docs/INFORME_ANALISIS_MuTAP.md §6, "Intended Behavior Repair, mecanica exacta").
Reimplemented on the AST (AssertionSplitter/AssertionRepairer, D3.1) instead of
MuTAP's `.split('==')` string parsing, and evaluated with a single Surefire pass
over every probe at once (D3.2, reusing F1's maven.py/surefire.py/sandbox.py
unchanged) instead of MuTAP's one-subprocess-per-assertion.

Deliberately uses the UNMASKED expected/actual that F1's surefire.py already
extracts -- the opposite of ChatTester's own policy of hiding those values to
avoid tautological oracles (D3.3). MuTAP's oracle is a regression oracle by
design: the PUT is the specification, so anchoring a rewritten assertion to the
PUT's real output is the entire point, not something to avoid.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from mutap_java import maven, shell, subject
from mutap_java.javatools_client import run_tool, run_tool_json
from mutap_java.model import RepairAction, Verdict

if TYPE_CHECKING:
    from mutap_java.sandbox import Workspace


def decide_action(verdict: Verdict, kind: str, actual: str | None) -> tuple[RepairAction, str | None]:
    """Pure policy: one probe's verdict + assertion kind -> repair action (+ the
    new literal value for REWRITE, taken from the probe's real `actual`, i.e.
    Surefire's "<was>"). See FASE_3_REPARACION.md §4.
    """
    if verdict == Verdict.PASS:
        return RepairAction.KEEP, None
    if verdict == Verdict.ASSERT_FAIL:
        if kind in ("TRUE", "FALSE"):
            return RepairAction.FLIP, None
        if kind == "EQUALS":
            if actual is None:
                return RepairAction.DISCARD, None  # couldn't extract a value -- not reparable
            return RepairAction.REWRITE, actual
        # EQUALS_NONLITERAL: a real assertEquals whose expected value is not a
        # literal REWRITE can rebuild (Integer.MAX_VALUE, Fraction.ZERO, a
        # constructor call). Same v1 boundary as OTHER, reached by a different
        # route, and dropped rather than fatal -- it used to throw from the Java
        # repairer and take the whole run down (F7 grid, 18 cells).
        return RepairAction.DISCARD, None  # OTHER / EQUALS_NONLITERAL: unsupported in v1 (D3.4)
    return RepairAction.DISCARD, None  # RUNTIME_ERROR / SKIPPED: prefix or assertion blew up


@dataclass
class RepairRecord:
    index: int
    kind: str
    assertion_original: str
    verdict: str
    action: RepairAction
    new_value: str | None
    assertion_final: str | None  # None if DISCARDed

    def to_json(self) -> dict:
        return {
            "index": self.index,
            "kind": self.kind,
            "assertion_original": self.assertion_original,
            "verdict": self.verdict,
            "action": self.action.value,
            "new_value": self.new_value,
            "assertion_final": self.assertion_final,
        }


@dataclass
class RepairResult:
    iut_src: str | None  # the reconstructed method source; None if nothing survived
    records: list[RepairRecord]
    regenerate: bool  # every assertion discarded, or the probe harness itself
    # failed -- F4's hook to re-prompt from scratch instead of repairing

    def to_json(self) -> dict:
        return {
            "iut_src": self.iut_src,
            "records": [r.to_json() for r in self.records],
            "regenerate": self.regenerate,
        }


def split(test_method_src: str, timeout: int = 30) -> list[dict]:
    """AssertionSplitter: one @Test method -> per-assertion manifest (index,
    kind, assertion_src, probe_method, probe_src), in statement order."""
    return run_tool_json("AssertionSplitter", [_write_tmp(test_method_src)], timeout=timeout)


def repair_source(test_method_src: str, plan: list[dict], timeout: int = 30) -> str:
    """AssertionRepairer: method + plan -> reconstructed method source."""
    method_path = _write_tmp(test_method_src)
    plan_path = method_path.with_suffix(".plan.json")
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return run_tool("AssertionRepairer", [method_path, plan_path], timeout=timeout)


def _write_tmp(content: str) -> Path:
    import tempfile

    fd = tempfile.NamedTemporaryFile(mode="w", suffix=".java", delete=False, encoding="utf-8")
    fd.write(content)
    fd.close()
    return Path(fd.name)


def repair(
    test_method_src: str,
    ws: "Workspace",
    package_name: str,
    probe_class_name: str,
    out_dir: Path,
    subject_name: str,
    timeout: int = maven.DEFAULT_TIMEOUT,
    test_import: str = "",
) -> RepairResult:
    """Full pipeline: split the method into probes, run them against the PUT
    ORIGINAL (the caller must ensure the sandbox's focal file is the pristine,
    unmutated source before calling this -- it is never swapped here), decide an
    action per assertion, reconstruct, and log the evidence.

    `test_import` (typically `entry.test_import` from RepoData) is forwarded to
    the probe class's shell: isNumber never needed anything beyond the focal
    class itself, so this went unnoticed until a subject whose control cases
    need extra JDK types (e.g. MapUtils.toString needing java.util.HashMap/Map,
    F5) surfaced the gap -- probes compiled fine for isNumber purely by luck of
    the subject, not because imports didn't matter in general.
    """
    manifest = split(test_method_src)
    if not manifest:
        return RepairResult(iut_src=test_method_src, records=[], regenerate=False)

    probe_methods_src = "\n".join(e["probe_src"] for e in manifest)
    rendered = shell.render_shell(package_name, probe_class_name, test_import)
    probe_class_src = shell.inject(rendered, probe_methods_src)

    probe_test_path = subject.test_source_path(ws.root, package_name, probe_class_name)
    probe_test_path.parent.mkdir(parents=True, exist_ok=True)
    probe_test_path.write_text(probe_class_src, encoding="utf-8")

    result = maven.compile_and_test(ws.root, probe_class_name, out_dir, subject_name, timeout=timeout)
    ws.reset()

    if result.infra_error is not None or not result.compiled:
        # Can't get a clean verdict for any assertion -- the whole repair attempt
        # is unusable, not just one assertion. Distinct from "every probe failed
        # cleanly" (which also sets regenerate, but DOES produce a records log).
        return RepairResult(iut_src=None, records=[], regenerate=True)

    records: list[RepairRecord] = []
    plan: list[dict] = []
    for entry in manifest:
        tc = result.case(entry["probe_method"])
        verdict = tc.verdict if tc is not None else Verdict.RUNTIME_ERROR
        actual = tc.actual if tc is not None else None
        action, new_value = decide_action(verdict, entry["kind"], actual)
        plan.append({"index": entry["index"], "action": action.value, "new_value": new_value})
        records.append(
            RepairRecord(
                index=entry["index"], kind=entry["kind"],
                assertion_original=entry["assertion_src"], verdict=verdict.value,
                action=action, new_value=new_value,
                assertion_final=None,  # filled in below once we have the reconstructed source
            )
        )

    if all(r.action == RepairAction.DISCARD for r in records):
        return RepairResult(iut_src=None, records=records, regenerate=True)

    iut_src = repair_source(test_method_src, plan)

    # Best-effort: annotate each KEPT/FLIPped/REWRITten record with its final
    # source line, by re-splitting the reconstructed method (same tool, so the
    # ordering contract holds) and matching by position among survivors.
    kept_indices = [r.index for r in records if r.action != RepairAction.DISCARD]
    try:
        final_manifest = split(iut_src)
        for pos, idx in enumerate(kept_indices):
            if pos < len(final_manifest):
                records[idx].assertion_final = final_manifest[pos]["assertion_src"]
    except Exception:
        pass  # evidence annotation only; never fail the repair over it

    return RepairResult(iut_src=iut_src, records=records, regenerate=False)
