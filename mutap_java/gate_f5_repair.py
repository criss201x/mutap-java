#!/usr/bin/env python3
"""Phase-5 amplitude check: behavior repair against MapUtils.toString
(jInstagram) -- a SECOND subject, from a different Maven project than Zappos,
demonstrating the STRING repair path (ComparisonFailure -> REWRITE with a real
String value, including the EMPTY-STRING edge case) that isNumber's boolean
oracle never exercised. Mirrors gate_f3.py's structure and control-case
methodology (FASE_5_VERIFICACION.md §3/§7 check #2), but is a separate script
rather than a subject-branch inside gate_f3.py: gate_f3.py's own control test
and assertions are isNumber-specific and already frozen as F3's evidence: no
reason to risk it.

Behavioral reference for the predicted actions: MapUtils.toString(Map) --
null -> "", empty map -> "{}", a map with a null key -> NullPointerException on
entry.getKey().toString(). Must run inside the container.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import behavior_repair, maven, sandbox, shell, subject
from mutap_java.model import RepairAction, Verdict

SUBJECT = "sachin-handiekar_jInstagram"
CLASS_NAME = "MapUtils"
METHOD_NAME = "toString"

CONTROL_TEST = """@Test
public void controlTest() {
    assertEquals("{}", MapUtils.toString(new HashMap<String, String>()));
    assertEquals("X", MapUtils.toString(null));
    Map<String, String> bad = new HashMap<String, String>();
    bad.put(null, "v");
    assertEquals("anything", MapUtils.toString(bad));
}
"""

# index -> predicted action, reasoned from the source (FASE_5_VERIFICACION.md §3):
#   toString(emptyMap) == "{}"   -- correct as written
#   toString(null) == ""         -- divergent (asserted "X"), the REWRITE target
#   toString(mapWithNullKey)     -- entry.getKey().toString() NPEs -- unreparable
PREDICTED = {
    0: RepairAction.KEEP,
    1: RepairAction.REWRITE,
    2: RepairAction.DISCARD,
}


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f5-repair-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    print(f"== F5 repair check: {SUBJECT} :: {CLASS_NAME}.{entry.method_statement} ==")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        result = behavior_repair.repair(
            CONTROL_TEST, ws, entry.package_name, "MapUtilsProbeTest", out_dir, SUBJECT,
            test_import=entry.test_import,
        )

        (out_dir / "repairs.jsonl").write_text(
            "\n".join(json.dumps(r.to_json()) for r in result.records) + "\n", encoding="utf-8"
        )
        (out_dir / "repair_result.json").write_text(json.dumps(result.to_json(), indent=2), encoding="utf-8")

        check("split produced 3 assertions", len(result.records) == 3)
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
            "REWRITE used the real observed value ('', the empty-string edge case)",
            rewrite_rec is not None and rewrite_rec.new_value == "",
        )

        check("reconstructed IUT is present (not None)", result.iut_src is not None)

        if result.iut_src is not None:
            (out_dir / "IUT.java").write_text(result.iut_src, encoding="utf-8")

            # Same regression-oracle invariant as F3: the reconstructed method
            # must compile and PASS against the pristine PUT.
            iut_class = "MapUtilsIUTTest"
            rendered = shell.render_shell(entry.package_name, iut_class, entry.test_import)
            iut_full = shell.inject(rendered, result.iut_src)
            test_path = subject.test_source_path(ws.root, entry.package_name, iut_class)
            test_path.parent.mkdir(parents=True, exist_ok=True)
            test_path.write_text(iut_full, encoding="utf-8")

            verify_dir = out_dir / "iut_verify"
            iut_result = maven.compile_and_test(ws.root, iut_class, verify_dir, SUBJECT)
            ws.reset()

            check("IUT compiles", iut_result.compiled)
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
    print(f"\nF5-REPAIR-GATE {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
