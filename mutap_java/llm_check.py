#!/usr/bin/env python3
"""Connectivity smoke test for the REAL configured LLM provider. Deliberately
separate from the `unit` suite and from the F0-F4 gates (which use
FixtureLLM/ScriptedLLM and must stay hermetic/offline): this makes one real
network call, so it belongs to the "verify the wiring before the real run"
step, not to the deterministic verification gates. See
docs/DECISION_MODELO_LLM.md.
"""
from __future__ import annotations

import os
import time

from mutap_java.llm import make_llm


def main() -> int:
    provider = os.environ.get("LLM_PROVIDER", "fixture")
    model = os.environ.get("LLM_MODEL", "")
    base_url = os.environ.get("LLM_BASE_URL", "")
    print(f"provider={provider} model={model!r} base_url={base_url!r}")

    if provider == "fixture":
        print("LLM_PROVIDER=fixture has no network to check; set LLM_PROVIDER=local "
              "(see docker/.env.example) before running this.")
        return 1

    llm = make_llm()
    print("-- sending a trivial completion request --")
    t0 = time.monotonic()
    try:
        response = llm.complete(
            "You are a helpful assistant.",
            "Reply with exactly one word: PONG",
        )
    except Exception as e:  # noqa: BLE001 -- top-level connectivity check, report and exit non-zero
        print(f"LLM-CHECK FAIL: {e}")
        return 1
    elapsed = time.monotonic() - t0

    print(f"-- response ({elapsed:.1f}s) --")
    print(response)

    ok = "PONG" in response.upper()
    print(f"\nLLM-CHECK {'OK' if ok else 'FAIL'} ({elapsed:.1f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
