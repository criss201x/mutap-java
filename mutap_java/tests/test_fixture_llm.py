#!/usr/bin/env python3
"""Phase-0 Gate 2 — the deterministic LLM double returns a structurally-valid Java
test method (has @Test, a void method, an assertion, balanced braces), routes by the
focal-method keyword, and is deterministic across calls. Stdlib only (no pytest)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.llm import FixtureLLM, make_llm  # noqa: E402


def structural_problems(code: str) -> list:
    problems = []
    if "@Test" not in code:
        problems.append("missing @Test")
    if " void " not in code:
        problems.append("missing void test method")
    if "assert" not in code.lower():
        problems.append("missing assertion")
    if code.count("{") == 0:
        problems.append("no method body")
    if code.count("{") != code.count("}"):
        problems.append("unbalanced braces")
    return problems


def main() -> int:
    llm = FixtureLLM()
    user = (
        "# Focal method\n"
        "public static boolean isNumber(String s) { ... }\n"
        "Generate a JUnit test method."
    )
    a = llm.complete("system", user)
    b = llm.complete("system", user)

    print("--- fixture output ---")
    print(a)
    print("----------------------")

    problems = structural_problems(a)
    if problems:
        print("GATE-LLM FAIL:", "; ".join(problems))
        return 1
    if a != b:
        print("GATE-LLM FAIL: non-deterministic output")
        return 1
    if "isNumber" not in a:
        print("GATE-LLM FAIL: keyword routing did not select the isNumber fixture")
        return 1
    if not isinstance(make_llm(), FixtureLLM):
        print("GATE-LLM FAIL: make_llm() should default to FixtureLLM")
        return 1

    print("GATE-LLM OK: deterministic, structurally-valid Java test method returned.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
