"""Minimal RepoData loader: extracts the one dataset entry F1 needs (focal method
signature, package, JUnit version, seed imports).

Resolves inquietud I4 (PLAN_MIGRACION §2/§10) not by rewriting ChatTester's stale,
machine-specific absolute paths (`/Users/zhi/...`), but by sidestepping them: the
focal class's and the generated test's location are derived from the standard
Maven layout (`src/main/java/<package>/<Class>.java`), which is stable across
machines and matches what shell.py/maven.py actually need.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FocalMethodEntry:
    class_name: str  # e.g. "Strings"
    method_name: str  # e.g. "isNumber"
    method_statement: str  # e.g. "isNumber(String s)"
    package_name: str  # e.g. "com.zappos.json.util"
    junit_version: int
    method_body: str
    test_import: str  # imports the seed/generated test may need beyond org.junit.*


def load_entry(repodata_path: Path, class_name: str, method_name: str) -> FocalMethodEntry:
    with open(repodata_path, encoding="utf-8") as f:
        data = json.load(f)

    for entry in data:
        under_test = entry.get("Under_test_method") or {}
        if under_test.get("Class_name") == class_name and under_test.get("Method_name") == method_name:
            test_method = entry["Test_method"]
            return FocalMethodEntry(
                class_name=class_name,
                method_name=method_name,
                method_statement=under_test["Method_statement"],
                package_name=under_test["packageName"],
                junit_version=int(under_test["Junit_version"]),
                method_body=under_test["Method_body"],
                test_import=test_method.get("Test_import", ""),
            )

    raise KeyError(f"{class_name}.{method_name} not found in {repodata_path}")


def focal_source_path(workspace_root: Path, package_name: str, class_name: str) -> Path:
    """Where the focal class lives inside the sandbox (standard Maven layout)."""
    pkg_path = Path(*package_name.split("."))
    return workspace_root / "src" / "main" / "java" / pkg_path / f"{class_name}.java"


def test_source_path(workspace_root: Path, package_name: str, test_class_name: str) -> Path:
    """Where the injected test class must be written for Maven to compile it."""
    pkg_path = Path(*package_name.split("."))
    return workspace_root / "src" / "test" / "java" / pkg_path / f"{test_class_name}.java"
