#!/usr/bin/env python3
"""Phase-1 Gate: end-to-end harness sanity check against the real Strings.isNumber
subject (Zappos), with no LLM involved. Four synthetic probes drive every verdict
path (PASS / ASSERT_FAIL without values / ASSERT_FAIL with expected-actual /
RUNTIME_ERROR), plus a broken-syntax scenario for the compile-failure path.

See FASE_1_ARNES.md §6 for the acceptance table this script evaluates. Must run
inside the container (needs Maven, JDK 8, and the ChatTester bind mount).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import maven, sandbox, shell, subject
from mutap_java.model import HarnessResult, Verdict

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"

PROBES_VALID = """
    @Test public void probe_pass() {
        assertTrue(Strings.isNumber("123"));
    }

    @Test public void probe_assert_boolean() {
        assertTrue(Strings.isNumber("12.3.4"));
    }

    @Test public void probe_assert_values() {
        assertEquals(false, Strings.isNumber("123"));
    }

    @Test public void probe_error() {
        String s = null;
        assertTrue(s.length() > 0);
    }
"""

# Deliberately unbalanced parenthesis: exercises the compile-failure path.
PROBE_BROKEN_SYNTAX = """
    @Test public void probe_broken() {
        assertTrue(Strings.isNumber("123")
    }
"""


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f1-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_scenario(
    ws_root: Path, entry: subject.FocalMethodEntry, test_methods: str, scenario_name: str, out_dir: Path
) -> HarnessResult:
    test_class = shell.test_class_name(CLASS_NAME)
    rendered = shell.render_shell(entry.package_name, test_class, entry.test_import)
    test_src = shell.inject(rendered, test_methods)

    test_path = subject.test_source_path(ws_root, entry.package_name, test_class)
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(test_src, encoding="utf-8")

    scen_dir = out_dir / scenario_name
    scen_dir.mkdir(parents=True, exist_ok=True)
    (scen_dir / f"{test_class}.java").write_text(test_src, encoding="utf-8")

    result = maven.compile_and_test(ws_root, test_class, scen_dir, SUBJECT)
    (scen_dir / "verdicts.json").write_text(json.dumps(result.to_json(), indent=2), encoding="utf-8")
    return result


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    print(f"== Gate F1: {SUBJECT} :: {entry.class_name}.{entry.method_statement} ==")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        print("-- scenario 1: valid probes --")
        r1 = run_scenario(ws.root, entry, PROBES_VALID, "scenario1_valid", out_dir)
        ws.reset()

        check("scenario1 compiles", r1.compiled)
        v = {tc.method: tc for tc in r1.testcases}
        check("scenario1 has exactly 4 testcases", len(r1.testcases) == 4)
        check("probe_pass -> PASS", v.get("probe_pass") is not None and v["probe_pass"].verdict == Verdict.PASS)

        pab = v.get("probe_assert_boolean")
        check(
            "probe_assert_boolean -> ASSERT_FAIL, no expected/actual",
            pab is not None and pab.verdict == Verdict.ASSERT_FAIL and pab.expected is None,
        )

        pav = v.get("probe_assert_values")
        check(
            "probe_assert_values -> ASSERT_FAIL, expected=false actual=true",
            pav is not None and pav.verdict == Verdict.ASSERT_FAIL
            and pav.expected == "false" and pav.actual == "true",
        )

        pe = v.get("probe_error")
        check(
            "probe_error -> RUNTIME_ERROR (NullPointerException)",
            pe is not None and pe.verdict == Verdict.RUNTIME_ERROR
            and pe.failure_type is not None and "NullPointerException" in pe.failure_type,
        )

        check(
            "all non-PASS testcases have an error_line",
            all(tc.error_line is not None for tc in r1.testcases if tc.verdict != Verdict.PASS),
        )

        print("-- scenario 2: broken syntax --")
        r2 = run_scenario(ws.root, entry, PROBE_BROKEN_SYNTAX, "scenario2_broken", out_dir)
        ws.reset()
        check("scenario2 fails to compile", r2.compiled is False)
        check("scenario2 has no testcases", len(r2.testcases) == 0)
        check("scenario2 is a real compile error, not infra noise", r2.infra_error is None)

    meta = {
        "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    all_ok = all(ok for _, ok in checks)
    (out_dir / "gate-result.json").write_text(
        json.dumps(
            {"checks": [{"label": l, "ok": ok} for l, ok in checks], "pass": all_ok}, indent=2
        ),
        encoding="utf-8",
    )
    print(f"\nGATE-F1 {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
