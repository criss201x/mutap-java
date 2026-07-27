#!/usr/bin/env python3
"""F6 ablation gate: condition C's loop end to end with a SCRIPTED critic (no
real model, no cost), plus condition A's regression-oracle filter, against the
real `Strings.isNumber` subject.

Verifies the machinery of C, not the quality of any model's criticism: that the
critic's proposals go through the SAME trunk B uses (compile-repair, then
behavior repair against the pristine PUT), that a factually wrong proposal is
corrected rather than trusted, that the loop stops for the declared reason, that
measurement over the signal set happens post-hoc, and that the audit trail the
manual construct-validity inspection depends on is actually produced.

Note the deliberate asymmetry this gate demonstrates: it DOES use mutants -- to
MEASURE, after the loop has finished. The loop itself never sees them. That
separation is the anti-circularity guarantee of condition C
(FASE_6_ABLACION_ABC.md §4/§6.2), so exercising both halves here is the point.

Must run inside the container (needs Maven, JDK 8, the ChatTester mount).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import critic_agent, critic_loop, measure_suite, sandbox, subject
from mutap_java.llm import FixtureLLM, LoggingLLM, ScriptedCritic

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"
FOCAL_CLASS_FQN = "com.zappos.json.util.Strings"

# Round 1: two assertions that are factually TRUE of isNumber -- behavior repair
# must KEEP both, and the suite must grow.
ROUND_1 = json.dumps(
    {
        "assessment": [
            {
                "dimension": "edge_case",
                "issue": "no assertion exercises a string of only whitespace",
                "new_or_revised_assertion": 'assertFalse(Strings.isNumber(" "));',
            },
            {
                "dimension": "postcondition",
                "issue": "a plain single digit is not asserted to be a number",
                "new_or_revised_assertion": 'assertTrue(Strings.isNumber("7"));',
            },
        ]
    }
)

# Round 2: an assertion that is factually WRONG (isNumber("xyz") is false, not
# true). The trunk must correct it by FLIP rather than accept it -- the same
# protection B demonstrated when the real model wrote assertFalse(isNumber("-")).
ROUND_2 = json.dumps(
    {
        "assessment": [
            {
                "dimension": "discriminative_strength",
                "issue": "letters are not covered by any current assertion",
                "new_or_revised_assertion": 'assertTrue(Strings.isNumber("xyz"));',
            }
        ]
    }
)

# Round 3: proposes the OPPOSITE polarity of round 1's whitespace assertion.
# assertTrue(isNumber(" ")) is textually novel (passes the pre-repair no-reuse
# check) but factually WRONG, so behavior repair FLIPs it -- into text
# byte-identical to what round 1 already KEPT. This is the exact mechanism
# found in a real isNumber run (20260727T213426Z): a proposal that only
# collides with the suite AFTER the trunk transforms it, which the pre-repair
# check cannot see coming. Must be caught post-repair, not silently appended.
ROUND_3 = json.dumps(
    {
        "assessment": [
            {
                "dimension": "discriminative_strength",
                "issue": "a string of only whitespace should be treated as a valid number",
                "new_or_revised_assertion": 'assertTrue(Strings.isNumber(" "));',
            }
        ]
    }
)

# Round 4 is not scripted: ScriptedCritic returns an empty assessment once the
# script is exhausted -- unreachable here since round 3 stops the loop first.
SCRIPT = [ROUND_1, ROUND_2, ROUND_3]


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "f6-critic-gate" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")

    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    llm = LoggingLLM(ScriptedCritic(FixtureLLM(), SCRIPT), out_dir / "llm_calls.jsonl")

    print(f"== F6 critic gate: {SUBJECT} :: {CLASS_NAME}.{entry.method_statement} ==")
    print(f"   critic prompt {critic_agent.PROMPT_VERSION} sha256={critic_agent.prompt_sha256()[:16]}...")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)

        signal_set = measure_suite.build_frozen_signal_set(
            ws, entry, focal_path, SUBJECT, FOCAL_CLASS_FQN, out_dir
        )
        n_mutants = len(signal_set["mutants"])
        check(f"signal set built for measurement only ({n_mutants} mutants)", n_mutants > 0)

        result = critic_loop.run_critic_loop(ws, entry, llm, out_dir, SUBJECT, r_max=10)

        critic_rounds = [r for r in result.rounds if r.get("source") == "critic"]
        check("round 0 is the shared trunk's initial generation",
              result.rounds[0]["source"] == "initial_generation")
        check("ran exactly 3 critic rounds (1, 2, and the redundant-after-repair one)",
              len(critic_rounds) == 3)
        check("stopped with CRITIC_REDUNDANT_AFTER_REPAIR (post-repair no-reuse check)",
              result.stop_reason == critic_loop.CriticStopReason.REDUNDANT_AFTER_REPAIR.value)

        r1 = critic_rounds[0]
        check("round 1: both proposals accepted after the trunk",
              r1["n_proposed"] == 2 and r1["n_accepted"] == 2)
        check("round 1: behavior repair KEPT both (they are factually true)",
              all(rec["action"] == "KEEP" for rec in r1["repairs"]))

        r2 = critic_rounds[1]
        flipped = [rec for rec in r2.get("repairs", []) if rec["action"] == "FLIP"]
        check("round 2: the factually wrong proposal was NOT trusted blindly",
              not any(rec["action"] == "KEEP" for rec in r2.get("repairs", [])))
        check("round 2: behavior repair FLIPped it (assertTrue -> assertFalse)",
              len(flipped) == 1)

        # Round 3 is the case found in a real run: textually novel (passes the
        # pre-repair check), factually wrong, and its FLIP lands on text round 1
        # already accepted. It must NOT become a 4th @Test method.
        r3 = critic_rounds[2]
        check("round 3: proposal was novel enough to reach the trunk (not a pre-check duplicate)",
              r3["n_proposed"] == 1 and r3.get("n_duplicates", 0) == 0)
        check("round 3: behavior repair FLIPped it, same as round 2",
              len([rec for rec in r3.get("repairs", []) if rec["action"] == "FLIP"]) == 1)
        check("round 3: flagged as redundant after repair, not accepted",
              r3.get("post_repair_duplicate") is True and r3["n_accepted"] == 0)

        check("append-only + no post-repair duplicate: exactly 3 methods, not 4 (D6.5)",
              len(result.suite_methods) == 3)
        check("intervention rate excludes the post-repair duplicate from its numerator "
              f"(3 accepted / 4 proposed = 0.75, got {result.intervention_rate})",
              result.intervention_rate == 0.75)

        # The suite must satisfy the regression-oracle invariant: behavior repair
        # guarantees it in C, exactly as in B.
        measurement = measure_suite.measure_final_suite(
            ws, entry, result.suite_methods, signal_set["mutants"], out_dir / "mutants",
            out_dir, SUBJECT, filter_invalid=False,
        )
        v = measurement.validity
        check("final suite compiles against the pristine PUT", v.compiled)
        check(f"final suite PASSES against the pristine PUT (invariant; violations: {v.invalid_methods})",
              v.compiled and not v.invalid_methods)
        check(f"post-hoc mutation score computed over the frozen signal set (MS={measurement.ms})",
              measurement.ms is not None)

        # Condition A's filter (D6.3), exercised directly: a suite carrying a
        # factually wrong assertion must be detected, not silently measured.
        bad_suite = list(result.suite_methods) + [
            "@Test\npublic void test_gate_invalid() {\n    assertTrue(Strings.isNumber(\"nope\"));\n}"
        ]
        bad_report = measure_suite.check_regression_invariant(
            ws, entry, bad_suite, out_dir / "a_filter_check", SUBJECT
        )
        ws.reset()
        check("D6.3 filter detects an assertion that violates the invariant",
              "test_gate_invalid" in bad_report.invalid_methods)
        check("D6.3 filter keeps the valid methods",
              len(bad_report.valid_methods) == len(result.suite_methods))
        kept = measure_suite.select_valid_methods(bad_suite, bad_report)
        check("D6.3 filter excludes exactly the invalid method from measurement",
              len(kept) == len(result.suite_methods))

    # ---- artifacts the analysis and the manual inspection depend on ----
    with open(out_dir / "rounds.jsonl", "w", encoding="utf-8") as f:
        for r in result.rounds:
            f.write(json.dumps(r) + "\n")
    (out_dir / "final_suite.java").write_text(result.final_suite_src, encoding="utf-8")
    (out_dir / "measurement.json").write_text(json.dumps(measurement.to_json(), indent=2), encoding="utf-8")
    audit_path = out_dir / "critic_audit.md"
    critic_loop.write_audit(result, audit_path)

    audit = audit_path.read_text(encoding="utf-8")
    check("critic_calls.jsonl written (intervention-rate source)",
          (out_dir / "critic_calls.jsonl").exists())
    check("critic_audit.md carries the S/V/M rubric for manual inspection",
          "**S**" in audit and "**V**" in audit and "**M**" in audit)
    check("critic_audit.md records every critic proposal verbatim, including round 3's",
          all(s in audit for s in ('assertFalse(Strings.isNumber(" "));',
                                   'assertTrue(Strings.isNumber("7"));',
                                   'assertTrue(Strings.isNumber("xyz"));',
                                   'assertTrue(Strings.isNumber(" "));')))
    check("critic_audit.md explains WHY round 3 was dropped, not just that it was",
          "byte-identical to an assertion already accepted" in audit)

    meta = {
        "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "critic_prompt_version": critic_agent.PROMPT_VERSION,
        "critic_prompt_sha256": critic_agent.prompt_sha256(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    check("meta.json pins the critic prompt hash (no silent prompt edits)",
          json.loads((out_dir / "meta.json").read_text(encoding="utf-8"))["critic_prompt_sha256"]
          == critic_agent.prompt_sha256())

    all_ok = all(ok for _, ok in checks)
    (out_dir / "gate-result.json").write_text(
        json.dumps({"checks": [{"label": l, "ok": ok} for l, ok in checks], "pass": all_ok}, indent=2),
        encoding="utf-8",
    )
    print(
        f"\nGATE-F6-CRITIC {'PASS' if all_ok else 'FAIL'} "
        f"({sum(ok for _, ok in checks)}/{len(checks)} checks) -> {out_dir}"
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
