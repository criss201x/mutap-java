#!/usr/bin/env python3
"""make_llm() provider routing: construction and error handling only -- no real
network calls (that's llm_check.py, deliberately NOT part of this host-only
suite). Confirms swapping providers/models is purely an env-var concern."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.llm import FixtureLLM, OllamaLLM, make_llm  # noqa: E402


def _with_env(**kwargs):
    old = {k: os.environ.get(k) for k in kwargs}
    os.environ.update({k: v for k, v in kwargs.items() if v is not None})
    for k, v in kwargs.items():
        if v is None:
            os.environ.pop(k, None)
    return old


def _restore_env(old: dict) -> None:
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    old = _with_env(LLM_PROVIDER=None, LLM_MODEL=None, LLM_BASE_URL=None, LLM_TEMPERATURE=None)
    try:
        check("no LLM_PROVIDER set -> defaults to FixtureLLM", isinstance(make_llm(), FixtureLLM))

        _with_env(LLM_PROVIDER="fixture")
        check("LLM_PROVIDER=fixture -> FixtureLLM", isinstance(make_llm(), FixtureLLM))

        _with_env(LLM_PROVIDER="local", LLM_MODEL="qwen2.5-coder:14b")
        llm = make_llm()
        check("LLM_PROVIDER=local -> OllamaLLM", isinstance(llm, OllamaLLM))
        check("OllamaLLM carries the configured model", llm.model == "qwen2.5-coder:14b")
        check("OllamaLLM defaults base_url to localhost:11434", llm.base_url == "http://localhost:11434")
        check("OllamaLLM defaults temperature to 0", llm.temperature == 0.0)

        _with_env(LLM_BASE_URL="http://llm:11434", LLM_TEMPERATURE="0.2")
        llm2 = make_llm()
        check("OllamaLLM honors LLM_BASE_URL override", llm2.base_url == "http://llm:11434")
        check("OllamaLLM honors LLM_TEMPERATURE override", llm2.temperature == 0.2)

        _with_env(LLM_PROVIDER="local", LLM_MODEL=None)
        try:
            make_llm()
            check("LLM_PROVIDER=local without LLM_MODEL raises", False)
        except ValueError:
            check("LLM_PROVIDER=local without LLM_MODEL raises", True)

        _with_env(LLM_PROVIDER="anthropic", LLM_MODEL=None)
        try:
            make_llm().complete("s", "u")
            check("deferred provider (anthropic) raises on use", False)
        except NotImplementedError:
            check("deferred provider (anthropic) raises on use", True)

        _with_env(LLM_PROVIDER="nonsense")
        try:
            make_llm()
            check("unknown provider raises ValueError", False)
        except ValueError:
            check("unknown provider raises ValueError", True)
    finally:
        _restore_env(old)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_llm_routing: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
