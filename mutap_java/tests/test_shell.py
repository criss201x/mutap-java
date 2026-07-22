#!/usr/bin/env python3
"""shell.py: render + inject produce compilable-looking JUnit4 skeletons. Stdlib only."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.shell import TOFILL_MARKER, inject, render_shell, test_class_name  # noqa: E402


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    check("test_class_name derives <Class>MutapTest", test_class_name("Strings") == "StringsMutapTest")

    shell = render_shell("com.zappos.json.util", "StringsMutapTest")
    check("shell declares the given package", "package com.zappos.json.util;" in shell)
    check("shell declares the given class name", "public class StringsMutapTest {" in shell)
    check("shell has the TOFILL marker", TOFILL_MARKER in shell)
    check("shell imports org.junit.Test", "import org.junit.Test;" in shell)
    check("shell has balanced braces", shell.count("{") == shell.count("}"))

    shell_with_extra = render_shell("com.zappos.json.util", "StringsMutapTest", "import java.util.List;")
    check("extra_imports are appended", "import java.util.List;" in shell_with_extra)

    probes = '@Test public void probe_pass() { assertTrue(true); }'
    injected = inject(shell, probes)
    check("inject removes the marker", TOFILL_MARKER not in injected)
    check("inject inlines the probe methods", "probe_pass" in injected)
    check("injected source has balanced braces", injected.count("{") == injected.count("}"))

    try:
        inject("no marker here", probes)
        check("inject raises without a marker", False)
    except ValueError:
        check("inject raises without a marker", True)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_shell: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
