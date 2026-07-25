#!/usr/bin/env python3
"""LoggingLLM: wraps any LLM, logs prompt/response/timing to JSONL, delegates
transparently -- including on failure. Host-only, no network (uses a fake inner
LLM)."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.llm import LoggingLLM  # noqa: E402


class _FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)

    def complete(self, system: str, user: str) -> str:
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    tmp = Path(tempfile.mkdtemp()) / "sub" / "llm_calls.jsonl"
    llm = LoggingLLM(_FakeLLM(["first response", "second response"]), tmp)

    check("log file's parent dir is created lazily", tmp.parent.is_dir())

    r1 = llm.complete("sys1", "prompt1")
    check("complete() returns the inner response unchanged", r1 == "first response")

    r2 = llm.complete("sys2", "prompt2")
    check("complete() returns the second call's response", r2 == "second response")

    lines = tmp.read_text(encoding="utf-8").strip().split("\n")
    check("two calls -> two log lines", len(lines) == 2)

    rec1 = json.loads(lines[0])
    check("call_index starts at 1", rec1["call_index"] == 1)
    check("prompt is logged verbatim", rec1["prompt"] == "prompt1")
    check("system is logged verbatim", rec1["system"] == "sys1")
    check("response is logged verbatim", rec1["response"] == "first response")
    check("elapsed_seconds is a non-negative number", isinstance(rec1["elapsed_seconds"], (int, float)) and rec1["elapsed_seconds"] >= 0)
    check("no error on a successful call", rec1["error"] is None)

    rec2 = json.loads(lines[1])
    check("call_index increments across calls", rec2["call_index"] == 2)

    # --- failure path: still logs, still re-raises ---
    tmp2 = Path(tempfile.mkdtemp()) / "llm_calls.jsonl"
    failing = LoggingLLM(_FakeLLM([RuntimeError("connection refused")]), tmp2)
    try:
        failing.complete("s", "u")
        check("a failing inner call re-raises", False)
    except RuntimeError:
        check("a failing inner call re-raises", True)

    rec_fail = json.loads(tmp2.read_text(encoding="utf-8").strip())
    check("a failed call is still logged", rec_fail["error"] == "connection refused")
    check("a failed call logs response=None", rec_fail["response"] is None)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_logging_llm: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
