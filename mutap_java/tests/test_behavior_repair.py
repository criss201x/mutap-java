#!/usr/bin/env python3
"""decide_action tested against every branch of the D3 policy table -- red/green
without Maven (compuerta 8a in FASE_3_REPARACION.md §4/§8)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.behavior_repair import decide_action  # noqa: E402
from mutap_java.model import RepairAction, Verdict  # noqa: E402


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- PASS: always KEEP, regardless of kind ---
    for kind in ("TRUE", "FALSE", "EQUALS", "OTHER"):
        action, val = decide_action(Verdict.PASS, kind, actual=None)
        check(f"PASS + {kind} -> KEEP", action == RepairAction.KEEP and val is None)

    # --- ASSERT_FAIL + TRUE/FALSE -> FLIP ---
    action, val = decide_action(Verdict.ASSERT_FAIL, "TRUE", actual=None)
    check("ASSERT_FAIL + TRUE -> FLIP", action == RepairAction.FLIP and val is None)
    action, val = decide_action(Verdict.ASSERT_FAIL, "FALSE", actual=None)
    check("ASSERT_FAIL + FALSE -> FLIP", action == RepairAction.FLIP and val is None)

    # --- ASSERT_FAIL + EQUALS -> REWRITE with the real value ---
    action, val = decide_action(Verdict.ASSERT_FAIL, "EQUALS", actual="true")
    check("ASSERT_FAIL + EQUALS (with actual) -> REWRITE('true')", action == RepairAction.REWRITE and val == "true")

    # --- ASSERT_FAIL + EQUALS but no extractable value -> DISCARD, not a guess ---
    action, val = decide_action(Verdict.ASSERT_FAIL, "EQUALS", actual=None)
    check("ASSERT_FAIL + EQUALS (no actual) -> DISCARD", action == RepairAction.DISCARD and val is None)

    # --- ASSERT_FAIL + OTHER (assertNull, fail, ...) -> DISCARD, unsupported in v1 ---
    action, val = decide_action(Verdict.ASSERT_FAIL, "OTHER", actual=None)
    check("ASSERT_FAIL + OTHER -> DISCARD (v1 limitation)", action == RepairAction.DISCARD)


    # The case that cost F7's grid 18 cells across four subjects: a real
    # assertEquals whose expected value is not a rebuildable literal
    # (Integer.MAX_VALUE, Fraction.ZERO). It used to reach the Java repairer and
    # throw, killing the run; it must degrade to DISCARD like any other v1 gap.
    check("ASSERT_FAIL + EQUALS_NONLITERAL -> DISCARD, not a crash",
          decide_action(Verdict.ASSERT_FAIL, "EQUALS_NONLITERAL", "42")
          == (RepairAction.DISCARD, None))
    check("EQUALS_NONLITERAL is dropped even when a value WAS extracted",
          decide_action(Verdict.ASSERT_FAIL, "EQUALS_NONLITERAL", "anything")[0]
          == RepairAction.DISCARD)
    check("PASS + EQUALS_NONLITERAL is still KEPT (only repair is unsupported)",
          decide_action(Verdict.PASS, "EQUALS_NONLITERAL", None)
          == (RepairAction.KEEP, None))
    # --- RUNTIME_ERROR / SKIPPED -> always DISCARD, regardless of kind ---
    for kind in ("TRUE", "FALSE", "EQUALS", "OTHER"):
        action, val = decide_action(Verdict.RUNTIME_ERROR, kind, actual=None)
        check(f"RUNTIME_ERROR + {kind} -> DISCARD", action == RepairAction.DISCARD)
    action, val = decide_action(Verdict.SKIPPED, "TRUE", actual=None)
    check("SKIPPED -> DISCARD", action == RepairAction.DISCARD)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_behavior_repair: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
