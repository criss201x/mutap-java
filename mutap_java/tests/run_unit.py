#!/usr/bin/env python3
"""Runs all Phase-1 host-only unit tests (no Maven, no mounted subjects needed).
Each test module is a standalone script with its own main(); this just sequences
them and aggregates the exit code."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent
MODULES = [
    "test_model", "test_surefire", "test_shell", "test_maven_timeout",
    "test_mutation_score", "test_behavior_repair", "test_prompts", "test_orchestrator",
    "test_llm_routing", "test_logging_llm", "test_critic_agent", "test_critic_loop", "test_partition",
]


def main() -> int:
    rc = 0
    for name in MODULES:
        print(f"--- {name} ---")
        ns = runpy.run_path(str(TESTS_DIR / f"{name}.py"), run_name="__unit__")
        rc |= ns["main"]()
        print()
    return rc


if __name__ == "__main__":
    sys.exit(main())
