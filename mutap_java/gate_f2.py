#!/usr/bin/env python3
"""Phase-2 Gate: generate the signal set for Strings.isNumber, freeze it, and
measure the Mutation Score with the FixtureLLM seed test (mutap_java/fixtures/
isNumber.java) -- no real LLM involved yet (that's F4).

Three hand-picked mutants with a verdict reasoned from the source (see
FASE_2_MUTANTES.md §7b) are looked up by (operator, line, mutated) -- not by id,
since id assignment is an incidental detail of traversal order, not part of the
contract -- and checked against their predicted verdict. Must run inside the
container (needs Maven, JDK 8, the ChatTester bind mount, and the mutator jar).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import mutation, mutation_score, sandbox, shell, subject
from mutap_java.llm import FixtureLLM
from mutap_java.model import MutantVerdict

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"
FOCAL_CLASS_FQN = "com.zappos.json.util.Strings"

# (operator, line, mutated-text) -> predicted verdict, reasoned from the source
# (Strings.java:112-125) against the 5 assertions in the isNumber.java fixture:
# isNumber("123")=true, isNumber("-4.5")=true, isNumber("12.3.4")=false,
# isNumber("")=false, isNumber(null)=false.
HAND_PICKED = [
    (
        "ROR", 120, "decimal != 1",
        MutantVerdict.KILLED,
        "on '-4.5', decimal=0 at the first '.', so 0!=1 is true -> returns false; "
        "the fixture expects true -> assertion failure",
    ),
    (
        "ROR", 112, "s.length() <= 0",
        MutantVerdict.SURVIVED,
        "length() is never negative, so <=0 is equivalent to ==0 for every input "
        "the fixture exercises -- an equivalent mutant",
    ),
    (
        "ROR", 116, "i <= s.length()",
        MutantVerdict.PROBLEMATIC,
        "on '123'/'-4.5' the loop reads one char past the end -> "
        "StringIndexOutOfBoundsException, not a clean assertion failure",
    ),
]


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f2-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def find_mutant(signal_set: dict, operator: str, line: int, mutated: str) -> dict | None:
    for m in signal_set["mutants"]:
        if m["operator"] == operator and m["line"] == line and m["mutated"] == mutated:
            return m
    return None


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    test_class = shell.test_class_name(CLASS_NAME)
    print(f"== Gate F2: {SUBJECT} :: {FOCAL_CLASS_FQN}.{entry.method_statement} ==")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)
        test_path = subject.test_source_path(ws.root, entry.package_name, test_class)

        # Seed test = the FixtureLLM double's canned isNumber.java (F0), injected
        # through the same shell as F1. No real LLM here -- that's F4's job.
        seed_methods = FixtureLLM().complete("system", f"Generate a JUnit test for {entry.method_statement}")
        rendered = shell.render_shell(entry.package_name, test_class, entry.test_import)
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(shell.inject(rendered, seed_methods), encoding="utf-8")
        ws.commit("inject seed test")

        print("-- generating mutants --")
        mutants_dir = out_dir / "mutants"
        raw_manifest = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
        deduped = mutation.dedup(raw_manifest, mutants_dir)
        checked = mutation.filter_stillborn(ws, mutants_dir, deduped, focal_path, out_dir)
        signal_set = mutation.build_signal_set(SUBJECT, FOCAL_CLASS_FQN, entry.method_statement, checked, mutants_dir)
        (out_dir / "signal_set.json").write_text(json.dumps(signal_set, indent=2), encoding="utf-8")

        check(f"generated >=15 mutants (got {signal_set['total_generated']})", signal_set["total_generated"] >= 15)
        check(
            f"stillborn filter discarded some nonatos (got {signal_set['total_stillborn']})",
            signal_set["total_stillborn"] > 0,
        )
        check("signal set has surviving (compilable) mutants", len(signal_set["mutants"]) > 0)

        print("-- measuring Mutation Score --")
        ms_dir = out_dir / "measure"
        per_mutant = mutation_score.measure(
            ws, mutants_dir, signal_set["mutants"], focal_path, test_class, ms_dir, SUBJECT
        )
        report = mutation_score.compute_ms(per_mutant)
        (out_dir / "mutation_score.json").write_text(json.dumps(report.to_json(), indent=2), encoding="utf-8")
        print(f"   MS = {report.ms}")

        check("some mutant KILLED", len(report.killed) > 0)
        check("some mutant SURVIVED or PROBLEMATIC", len(report.survived) + len(report.problematic) > 0)

        print("-- hand-picked mutants (predicted from the source) --")
        for operator, line, mutated, expected, reason in HAND_PICKED:
            m = find_mutant(signal_set, operator, line, mutated)
            if m is None:
                check(f"{operator} L{line} '{mutated}' found in signal set", False)
                continue
            actual = per_mutant.get(m["id"])
            check(
                f"{m['id']} ({operator} L{line} '{mutated}') -> {expected.value} [{reason}]",
                actual == expected,
            )

    meta = {
        "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    all_ok = all(ok for _, ok in checks)
    (out_dir / "gate-result.json").write_text(
        json.dumps({"checks": [{"label": l, "ok": ok} for l, ok in checks], "pass": all_ok}, indent=2),
        encoding="utf-8",
    )
    print(f"\nGATE-F2 {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
