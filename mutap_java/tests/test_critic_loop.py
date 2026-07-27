#!/usr/bin/env python3
"""Condition C's pure logic: stop reasons, the intervention-rate diagnostic, the
audit trail, condition A's regression-oracle filter, and the structured-output
extension of the LLM facade. Host-only, no Maven (FASE_6_ABLACION_ABC.md §6.1)."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java import critic_loop, measure_suite  # noqa: E402
from mutap_java.critic_loop import CriticLoopResult, CriticStopReason  # noqa: E402
from mutap_java.llm import LoggingLLM, ScriptedCritic  # noqa: E402
from mutap_java.measure_suite import ValidityReport  # noqa: E402


class _EchoLLM:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, system: str, user: str) -> str:
        self.calls += 1
        return "```java\n@Test\npublic void t() { assertTrue(true); }\n```"


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- stop reasons are explicit analogues of B's, not incidental ---
    check("NO_PROPOSALS mirrors NO_UNUSED_SURVIVORS",
          CriticStopReason.NO_PROPOSALS.value == "CRITIC_NO_PROPOSALS")
    check("FIXPOINT is its own reason", CriticStopReason.FIXPOINT.value == "CRITIC_FIXPOINT")
    check("ROUND_BUDGET matches B's name exactly (comparable budgets)",
          CriticStopReason.ROUND_BUDGET.value == "ROUND_BUDGET")
    check("PARSE_ERROR is distinct from NO_PROPOSALS (a broken critic is visible)",
          CriticStopReason.PARSE_ERROR.value != CriticStopReason.NO_PROPOSALS.value)
    check("REDUNDANT_AFTER_REPAIR is its own reason, distinct from ONLY_DUPLICATES",
          CriticStopReason.REDUNDANT_AFTER_REPAIR.value not in
          (CriticStopReason.ONLY_DUPLICATES.value, CriticStopReason.FIXPOINT.value))

    # --- intervention rate: the anti-circularity diagnostic (§5.3) ---
    r = CriticLoopResult(n_proposed_total=6, n_accepted_total=3)
    check("intervention rate = accepted/proposed", r.intervention_rate == 0.5)
    check("rate is None (not 0) when nothing was ever proposed",
          CriticLoopResult(n_proposed_total=0, n_accepted_total=0).intervention_rate is None)
    check("rate 0.0 when proposals all died in the trunk -- C collapsed to A",
          CriticLoopResult(n_proposed_total=4, n_accepted_total=0).intervention_rate == 0.0)

    # --- the no-reuse rule (analogue of B's D4.3), added after the first pilot ---
    check("ONLY_DUPLICATES is its own stop reason",
          CriticStopReason.ONLY_DUPLICATES.value == "CRITIC_ONLY_DUPLICATES")
    check("normalization ignores indentation",
          critic_loop.normalize_assertion("   assertTrue(x());  ")
          == critic_loop.normalize_assertion("assertTrue(x());"))
    check("normalization ignores a trailing semicolon",
          critic_loop.normalize_assertion("assertTrue(x())")
          == critic_loop.normalize_assertion("assertTrue(x());"))
    # The pilot's actual failure mode: the same assertion re-proposed verbatim.
    check("an identical re-proposal normalizes to the same key",
          critic_loop.normalize_assertion('    assertFalse(Strings.isNumber("123 "));')
          == critic_loop.normalize_assertion('assertFalse(Strings.isNumber("123 "))'))
    # Must NOT over-normalize: a space inside a string literal is a different test.
    check("a space inside a string literal is NOT normalized away",
          critic_loop.normalize_assertion('assertFalse(Strings.isNumber("123 "));')
          != critic_loop.normalize_assertion('assertFalse(Strings.isNumber("123"));'))
    check("duplicates are excluded from the numerator, so a repetitive critic "
          "shows a low rate rather than a misleading 1.0",
          CriticLoopResult(n_proposed_total=27, n_accepted_total=9,
                           n_duplicate_total=18).intervention_rate == 1 / 3)

    # --- what the critic is shown as "current assertions" is suite text only ---
    text = critic_loop.current_assertions_text(["@Test\npublic void a() { x(); }",
                                                "@Test\npublic void b() { y(); }"])
    check("current_assertions_text concatenates the suite methods",
          "public void a()" in text and "public void b()" in text)
    check("current_assertions_text adds no provenance/verdict/repair-action text",
          not any(w in text for w in ("KEEP", "FLIP", "REWRITE", "DISCARD", "expected", "mutant")))

    # --- ScriptedCritic: ordered structured replies, then empty forever ---
    inner = _EchoLLM()
    sc = ScriptedCritic(inner, ['{"assessment": [{"dimension": "edge_case", "issue": "i",'
                               ' "new_or_revised_assertion": "assertTrue(x());"}]}'])
    first = sc.complete_structured("s", "u", {})
    second = sc.complete_structured("s", "u", {})
    check("ScriptedCritic returns the scripted assessment first", "edge_case" in first)
    check("ScriptedCritic then returns an empty assessment (natural stop)",
          json.loads(second)["assessment"] == [])
    check("ScriptedCritic delegates plain complete() to the inner LLM",
          "assertTrue" in sc.complete("s", "u") and inner.calls == 1)

    # --- LoggingLLM logs structured calls with kind="structured" ---
    with tempfile.TemporaryDirectory() as td:
        log = Path(td) / "calls.jsonl"
        wrapped = LoggingLLM(ScriptedCritic(_EchoLLM(), ['{"assessment": []}']), log)
        wrapped.complete("sys", "text prompt")
        wrapped.complete_structured("sys", "structured prompt", {"type": "object"})
        records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        check("both calls are logged", len(records) == 2)
        check("text call is tagged kind=text", records[0]["kind"] == "text")
        check("structured call is tagged kind=structured", records[1]["kind"] == "structured")
        check("structured call logs its prompt and response",
              records[1]["prompt"] == "structured prompt" and "assessment" in records[1]["response"])

        # A provider without the capability must fail loudly, not fall back to
        # unconstrained text (which would silently defeat the schema).
        plain = LoggingLLM(_EchoLLM(), Path(td) / "plain.jsonl")
        try:
            plain.complete_structured("s", "u", {})
            ok = False
        except TypeError:
            ok = True
        check("structured call on a text-only provider raises TypeError", ok)

    # --- D6.3: the regression-oracle filter that makes condition A interpretable ---
    methods = [
        "@Test\npublic void test_good() { assertTrue(true); }",
        "@Test\npublic void test_bad() { assertTrue(false); }",
    ]
    report = ValidityReport(compiled=True, valid_methods=["test_good"],
                            invalid_methods=["test_bad"])
    check("violation rate counts failures against the pristine PUT", report.violation_rate == 0.5)
    kept = measure_suite.select_valid_methods(methods, report)
    check("only the invariant-respecting method is measured", len(kept) == 1)
    check("the kept one is the valid one", "test_good" in kept[0])
    check("no violations -> rate 0.0",
          ValidityReport(compiled=True, valid_methods=["a"], invalid_methods=[]).violation_rate == 0.0)
    check("empty suite -> rate None, not a division by zero",
          ValidityReport(compiled=True, valid_methods=[], invalid_methods=[]).violation_rate is None)

    # --- the audit trail the manual inspection reads (§5) ---
    result = CriticLoopResult(
        rounds=[
            {"round": 0, "source": "initial_generation", "n_accepted": 1},
            {"round": 1, "source": "critic", "n_proposed": 1, "n_accepted": 1,
             "proposals": [{"dimension": "edge_case", "issue": "empty string unchecked",
                            "assertion": 'assertFalse(Strings.isNumber(""));'}],
             "repairs": [{"assertion_original": 'assertFalse(Strings.isNumber(""))',
                          "action": "KEEP", "new_value": None}]},
        ],
        stop_reason="CRITIC_NO_PROPOSALS", n_proposed_total=1, n_accepted_total=1,
    )
    with tempfile.TemporaryDirectory() as td:
        audit = Path(td) / "critic_audit.md"
        critic_loop.write_audit(result, audit)
        body = audit.read_text(encoding="utf-8")
        check("audit records the dimension", "edge_case" in body)
        check("audit records the critic's own words (the S/V/M rubric input)",
              "empty string unchecked" in body)
        check("audit records the proposed assertion", 'assertFalse(Strings.isNumber(""))' in body)
        check("audit records what the trunk did with it", "KEEP" in body)
        check("audit states the classification rubric", "**S**" in body and "**V**" in body)
        check("audit omits the non-critic round 0", "## Round 0" not in body)

    # A FIXPOINT round can carry a MIX of fresh (attempted) and duplicate
    # (dropped, never sent to the trunk) proposals -- the audit must flag the
    # duplicates so a reader isn't confused by a "repairs" count smaller than
    # the "proposals" count with no explanation.
    fixpoint_result = CriticLoopResult(
        rounds=[
            {"round": 1, "source": "critic", "n_proposed": 2, "n_accepted": 0,
             "n_duplicates": 1,
             "proposals": [
                 {"dimension": "edge_case", "issue": "fresh one",
                  "assertion": "assertTrue(f());"},
                 {"dimension": "postcondition", "issue": "already covered",
                  "assertion": "assertFalse(g());"},
             ],
             "compile_error": "cannot find symbol",
             "repairs": []}
        ],
        stop_reason="CRITIC_FIXPOINT", n_proposed_total=2, n_accepted_total=0,
        n_duplicate_total=1,
    )
    with tempfile.TemporaryDirectory() as td:
        audit = Path(td) / "critic_audit.md"
        critic_loop.write_audit(fixpoint_result, audit)
        body = audit.read_text(encoding="utf-8")
        check("FIXPOINT round shows both proposals, not '_No proposals._'",
              "fresh one" in body and "already covered" in body)
        check("FIXPOINT round flags the duplicate that was dropped",
              "already in the suite and were dropped" in body)
        check("FIXPOINT round reports the compile failure", "never compiled" in body)

    # The post-repair collision found in a real run: a proposal is textually
    # novel (passes the pre-repair check) but a FLIP lands it on text an earlier
    # round already accepted. write_audit must explain this, not just show
    # n_accepted=0 with no context.
    redundant_result = CriticLoopResult(
        rounds=[
            {"round": 3, "source": "critic", "n_proposed": 1, "n_accepted": 0,
             "n_duplicates": 0, "post_repair_duplicate": True,
             "proposals": [{"dimension": "discriminative_strength", "issue": "whitespace polarity",
                            "assertion": 'assertTrue(Strings.isNumber(" "));'}],
             "repairs": [{"assertion_original": 'assertTrue(Strings.isNumber(" "))',
                          "action": "FLIP", "new_value": None}]}
        ],
        stop_reason="CRITIC_REDUNDANT_AFTER_REPAIR", n_proposed_total=1, n_accepted_total=0,
    )
    with tempfile.TemporaryDirectory() as td:
        audit = Path(td) / "critic_audit.md"
        critic_loop.write_audit(redundant_result, audit)
        body = audit.read_text(encoding="utf-8")
        check("post-repair-duplicate round shows the original proposal", "whitespace polarity" in body)
        check("post-repair-duplicate round shows the FLIP", "FLIP" in body)
        check("post-repair-duplicate round explains it was dropped, not silently absorbed",
              "byte-identical to an assertion already accepted" in body)

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    print(f"test_critic_loop: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
