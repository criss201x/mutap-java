#!/usr/bin/env python3
"""prompts.py + ScriptedLLM: the augmented prompt carries the surviving mutant's
source, and the scripted double routes per round. Host-only (no Maven)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java import prompts  # noqa: E402
from mutap_java.llm import ScriptedLLM  # noqa: E402

FOCAL_BODY = "public static boolean isNumber(String s){ return s != null; }"
MUTATED_SRC = "public static boolean isNumber(String s){ if(s.charAt(0) < '-') return false; }"


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- initial prompt ---
    p = prompts.initial_prompt("com.zappos.json.util", "Strings", "isNumber(String s)", FOCAL_BODY)
    check("initial: names the focal method", "isNumber(String s)" in p)
    check("initial: includes the focal body", "return s != null" in p)
    check("initial: asks for a fenced return", "```" in p)
    check("initial: does NOT leak the Codex completion trick", "def test()" not in p)

    # --- augmented prompt ---
    ap = prompts.augmented_prompt(
        "com.zappos.json.util", "Strings", "isNumber(String s)", FOCAL_BODY,
        current_test_method="@Test public void t(){ assertTrue(Strings.isNumber(\"1\")); }",
        mutated_method_src=MUTATED_SRC,
    )
    check("augmented: contains the mutated method source verbatim (pattern 2)", MUTATED_SRC in ap)
    check("augmented: contains the current test method", "assertTrue(Strings.isNumber(\"1\"))" in ap)
    check("augmented: still shows the unmutated focal method", "return s != null" in ap)
    check("augmented: asks for fail-on-mutant/pass-on-original", "fail on the mutated" in ap and "pass on the original" in ap)

    # --- ScriptedLLM routing ---
    llm = ScriptedLLM(
        routes=[
            ("s.charAt(0) < '-'", "RESP_M014"),
            ("c <= '.'", "RESP_M025"),
        ],
        fallback="RESP_INITIAL",
    )
    check("scripted: no route matched -> fallback (initial round)", llm.complete("s", "just a plain prompt") == "RESP_INITIAL")
    check("scripted: routes on the mutant text present in the augmented prompt", llm.complete("s", ap) == "RESP_M014")
    check("scripted: first matching route wins", llm.complete("s", "has s.charAt(0) < '-' and c <= '.'") == "RESP_M014")
    check("scripted: a different mutant routes elsewhere", llm.complete("s", "mutated with c <= '.' inside") == "RESP_M025")

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_prompts: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
