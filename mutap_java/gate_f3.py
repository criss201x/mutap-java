#!/usr/bin/env python3
"""Phase-3 Gate: behavior repair against Strings.isNumber (Zappos), no LLM
involved -- an adversarial hand-written control test method exercises KEEP,
FLIP, REWRITE and DISCARD deterministically (FASE_3_REPARACION.md §8b), and the
strongest check is the regression-oracle invariant: the reconstructed method
must compile AND PASS against the PUT ORIGINAL. Must run inside the container.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import behavior_repair, maven, sandbox, shell, subject
from mutap_java.model import RepairAction, Verdict

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"

CONTROL_TEST = """@Test
public void controlTest() {
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("12.3.4"));
    assertEquals(true, Strings.isNumber("12.3.4"));
    assertTrue(Strings.isNumber("abc".substring(10)));
}
"""

# index -> predicted action, reasoned from the source (same reference values as
# F2's hand-picked mutants: isNumber("123")=true, isNumber("12.3.4")=false).
PREDICTED = {
    0: RepairAction.KEEP,  # correct as written
    1: RepairAction.FLIP,  # assertTrue, but isNumber("12.3.4") is false
    2: RepairAction.REWRITE,  # assertEquals(true, ...), but the real value is false
    3: RepairAction.DISCARD,  # "abc".substring(10) throws StringIndexOutOfBoundsException
}


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f3-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    print(f"== Gate F3: {SUBJECT} :: {CLASS_NAME}.{entry.method_statement} ==")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        result = behavior_repair.repair(
            CONTROL_TEST, ws, entry.package_name, "StringsProbeTest", out_dir, SUBJECT,
            test_import=entry.test_import,
        )

        (out_dir / "repairs.jsonl").write_text(
            "\n".join(json.dumps(r.to_json()) for r in result.records) + "\n", encoding="utf-8"
        )
        (out_dir / "repair_result.json").write_text(json.dumps(result.to_json(), indent=2), encoding="utf-8")

        check("split produced 4 assertions", len(result.records) == 4)
        check("did not need to regenerate (some assertion survived)", not result.regenerate)

        for idx, expected_action in PREDICTED.items():
            rec = next((r for r in result.records if r.index == idx), None)
            check(
                f"assertion {idx} ({rec.kind if rec else '?'}) -> {expected_action.value} "
                f"[{rec.assertion_original if rec else '?'}]",
                rec is not None and rec.action == expected_action,
            )

        rewrite_rec = next((r for r in result.records if r.action == RepairAction.REWRITE), None)
        check(
            "REWRITE used the real observed value ('false')",
            rewrite_rec is not None and rewrite_rec.new_value == "false",
        )

        check("reconstructed IUT is present (not None)", result.iut_src is not None)

        if result.iut_src is not None:
            (out_dir / "IUT.java").write_text(result.iut_src, encoding="utf-8")

            # The regression-oracle invariant: the reconstructed method must
            # compile AND PASS against the PUT ORIGINAL -- repair() never swaps
            # the focal class, only the probe/test file, so it's still pristine.
            iut_class = "StringsIUTTest"
            rendered = shell.render_shell(entry.package_name, iut_class, entry.test_import)
            iut_full = shell.inject(rendered, result.iut_src)
            test_path = subject.test_source_path(ws.root, entry.package_name, iut_class)
            test_path.parent.mkdir(parents=True, exist_ok=True)
            test_path.write_text(iut_full, encoding="utf-8")

            verify_dir = out_dir / "iut_verify"
            iut_result = maven.compile_and_test(ws.root, iut_class, verify_dir, SUBJECT)
            ws.reset()

            check("IUT compiles", iut_result.compiled)
            # The IUT is ONE @Test method with its surviving assertions as
            # statements inside it (same shape as the original), so Surefire
            # reports exactly one <testcase> -- not one per assertion, that
            # granularity only exists in the probe class AssertionSplitter builds.
            check(
                "IUT PASSES against the PUT original (regression-oracle invariant)",
                iut_result.compiled
                and len(iut_result.testcases) == 1
                and all(tc.verdict == Verdict.PASS for tc in iut_result.testcases),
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
    print(f"\nGATE-F3 {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
