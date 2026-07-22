#!/usr/bin/env python3
"""maven.py's timeout path, tested WITHOUT Maven (RF1 in FASE_1_ARNES.md §8: a
`sleep` subprocess exercises the exact same code as a slow `mvn`, at zero cost).
Also checks the happy path of `run()` on a trivial command.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.maven import run  # noqa: E402


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    rc, out, err, timed_out = run(["echo", "hello"], cwd=Path("."), timeout=5)
    check("run(): fast command does not time out", timed_out is False)
    check("run(): fast command returns rc=0", rc == 0)
    check("run(): stdout is captured", "hello" in out)

    rc, out, err, timed_out = run(["sleep", "5"], cwd=Path("."), timeout=1)
    check("run(): slow command times out", timed_out is True)
    check("run(): timed-out command has no returncode", rc is None)

    rc, out, err, timed_out = run(["sh", "-c", "exit 1"], cwd=Path("."), timeout=5)
    check("run(): non-zero exit is not a timeout", timed_out is False)
    check("run(): non-zero exit code is surfaced", rc == 1)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_maven_timeout: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
