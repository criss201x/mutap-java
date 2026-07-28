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


def list_focal_methods(java_file: Path, timeout: int = 60) -> list:
    """Candidate focal methods of a source file, read from the source itself.

    The ChatTester subjects come with RepoData describing their focal methods;
    F7's, checked out from Defects4J's repositories, do not. Everything an entry
    needs is in the source anyway, so it is parsed out with the same JavaParser
    the mutator uses (`mutap.FocalMethodLister`) instead of being curated.
    """
    from mutap_java.javatools_client import run_tool_json

    return run_tool_json("FocalMethodLister", [str(java_file)], timeout=timeout)


def entry_from_source(
    java_file: Path,
    method_name: str,
    method_statement: "str | None" = None,
    junit_version: int = 4,
    test_import: str = "",
) -> FocalMethodEntry:
    """Build a FocalMethodEntry from a source file, for subjects with no RepoData.

    `method_statement` disambiguates overloads; without it the first match by
    name wins, which is only safe when the name is unique in the class.

    `test_import` defaults to empty rather than guessing: since F7 the shell
    carries a default java.util block and compile-repair can add whatever else a
    generated test turns out to need, so there is no reason to invent an import
    list here.
    """
    methods = list_focal_methods(java_file)
    matches = [m for m in methods if m["method_name"] == method_name]
    if method_statement is not None:
        matches = [m for m in matches if m["method_statement"] == method_statement]
    if not matches:
        raise KeyError(
            f"{method_name}({method_statement or '...'}) not found in {java_file}; "
            f"available: {sorted({m['method_name'] for m in methods})}"
        )
    if len(matches) > 1:
        raise KeyError(
            f"{method_name} is overloaded in {java_file}; pass method_statement to "
            f"disambiguate: {[m['method_statement'] for m in matches]}"
        )
    m = matches[0]
    return FocalMethodEntry(
        class_name=m["class_name"],
        method_name=m["method_name"],
        method_statement=m["method_statement"],
        package_name=m["package_name"],
        junit_version=junit_version,
        method_body=m["method_body"],
        test_import=test_import,
    )


def load_entry_for_run(
    workspace_root: Path,
    repodata: Path,
    class_name: str,
    method_name: str,
) -> FocalMethodEntry:
    """The entry for a run, from whichever subject source is configured.

    MUTAP_SUBJECT_SOURCE=repodata (default) reads ChatTester's RepoData;
    =d4j derives the entry from the source itself, for the projects
    d4j_provision.py checks out, which have none. In the d4j case the package
    cannot be inferred from a dataset, so MUTAP_PACKAGE carries it, and
    MUTAP_STATEMENT disambiguates overloads -- commons-lang has ten
    `ArrayUtils.insert`, so a name alone is not an identifier there.
    """
    import os

    if os.environ.get("MUTAP_SUBJECT_SOURCE", "repodata").strip().lower() != "d4j":
        return load_entry(repodata, class_name, method_name)

    package = os.environ.get("MUTAP_PACKAGE", "").strip()
    if not package:
        raise ValueError("MUTAP_SUBJECT_SOURCE=d4j requires MUTAP_PACKAGE")
    statement = os.environ.get("MUTAP_STATEMENT", "").strip() or None
    return entry_from_source(
        focal_source_path(workspace_root, package, class_name), method_name, statement
    )


def focal_source_path(workspace_root: Path, package_name: str, class_name: str) -> Path:
    """Where the focal class lives inside the sandbox (standard Maven layout)."""
    pkg_path = Path(*package_name.split("."))
    return workspace_root / "src" / "main" / "java" / pkg_path / f"{class_name}.java"


def test_source_path(workspace_root: Path, package_name: str, test_class_name: str) -> Path:
    """Where the injected test class must be written for Maven to compile it."""
    pkg_path = Path(*package_name.split("."))
    return workspace_root / "src" / "test" / "java" / pkg_path / f"{test_class_name}.java"
