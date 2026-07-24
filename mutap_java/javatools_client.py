"""Client-side helpers for invoking our Java tools.

mutap_java/java_tools/ (the Maven module) bundles several tool classes into ONE
self-contained fat jar (javatools.jar) built at image-build time -- FocalMethodMutator
(F2), AssertionSplitter/AssertionRepairer (F3), more later. Since one jar now
serves several tools, callers invoke a class explicitly via -cp rather than
relying on a single Main-Class (see FASE_3_REPARACION.md D3.1).
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

DEFAULT_JAR = Path("/opt/mutap/mutap_java/java_tools/target/javatools.jar")


def jar_path() -> Path:
    return Path(os.environ.get("MUTAP_JAVATOOLS_JAR", str(DEFAULT_JAR)))


def run_tool(class_name: str, args: list, timeout: int = 60) -> str:
    """Run `mutap.<class_name>` from the shared jar; returns its raw stdout."""
    proc = subprocess.run(
        ["java", "-cp", str(jar_path()), f"mutap.{class_name}", *[str(a) for a in args]],
        capture_output=True, text=True, timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"mutap.{class_name} failed (rc={proc.returncode}): {proc.stderr}")
    return proc.stdout


def run_tool_json(class_name: str, args: list, timeout: int = 60) -> Any:
    return json.loads(run_tool(class_name, args, timeout))
