#!/usr/bin/env python3
"""F7 stage-1 screening: measure the raw mutation surface of every focal method
available in the locally mounted RepoData projects.

Cheap by design -- the JavaParser mutator only, no Maven and no LLM -- because
its job is to narrow hundreds of candidates down to the few dozen worth paying
to screen properly in stage 2 (FASE_7_ESCALA_Y_PARTICION.md §3.2).

Surface is a NECESSARY but not sufficient criterion, and the project already has
the counterexample: `Strings.isNumber` has 35 raw mutants and B still saturates
at 22 of 24 killable. Stage 2 (`subject_screen.py`) is what measures headroom.

Output: out/f7_surface_survey.json, deliberately NOT versioned -- it carries
fields derived from ChatTester's RepoData, which is all-rights-reserved
(FASE_0 §4). It is regenerable by re-running this command.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from mutap_java import mutation, subject

REPODATA = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
REPOS = Path(os.environ.get("MUTAP_REPOS_ROOT", "/opt/thirdparty/ChatTester/Repos"))
OUT = Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out")) / "f7_surface_survey.json"

PROJECTS = [
    "Zappos_zappos-json",
    "sachin-handiekar_jInstagram",
    "tabulapdf_tabula-java",
]

#: Which subject source to survey: RepoData (the ChatTester subjects) or a tree
#: of projects provisioned by d4j_provision.py, which have no RepoData.
SOURCE = os.environ.get("MUTAP_SURVEY_SOURCE", "repodata").strip().lower()
D4J_ROOT = Path(os.environ.get("MUTAP_THIRDPARTY_ROOT", "/opt/mutap/out/d4j_subjects"))

#: Types a generated test can construct with no knowledge beyond the JDK. The
#: F7 screening showed why this filter has to come FIRST: every candidate whose
#: signature demanded a project type (Ruling, TextChunk, ZapposJson) failed, and
#: not for want of harness support -- the model could not build a meaningful
#: instance. Filtering on the signature costs nothing; discovering it by running
#: condition A costs minutes per candidate.
JDK_TYPES = {
    "int", "long", "double", "float", "boolean", "char", "byte", "short", "void",
    "String", "CharSequence", "Object", "Integer", "Long", "Double", "Float",
    "Boolean", "Character", "Byte", "Short", "Number", "StringBuilder",
    "List", "Map", "Set", "Collection", "Iterable", "Comparator", "Class",
    "T", "E", "K", "V", "?",
}


def _base_types(type_str: str) -> set:
    """Every identifier in a type expression, stripped of arrays and generics."""
    import re

    return {t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", type_str)}


def jdk_only_signature(m: dict) -> bool:
    """True if the method can be called using JDK types alone."""
    types: set = set()
    for t in m.get("param_types", []):
        types |= _base_types(t)
    return types <= JDK_TYPES


def survey_d4j(tmp: Path) -> list:
    """Survey projects provisioned from Defects4J's repositories.

    Candidates are narrowed by signature before the mutator runs: only public
    static methods whose parameters are JDK types, and only those with at least
    one parameter (a no-arg method has no input to discriminate mutants with).
    """
    from mutap_java import subject as subject_mod

    rows: list = []
    manifest = D4J_ROOT / "provision_manifest.json"
    projects = ([e["subject"] for e in json.loads(manifest.read_text(encoding="utf-8"))]
                if manifest.exists()
                else sorted(p.name for p in D4J_ROOT.iterdir() if p.is_dir()))

    for proj in projects:
        src_root = D4J_ROOT / proj / "src" / "main" / "java"
        if not src_root.is_dir():
            print(f"   skip {proj}: no {src_root}", file=sys.stderr)
            continue
        n_cand = 0
        for java in sorted(src_root.rglob("*.java")):
            try:
                methods = subject_mod.list_focal_methods(java, timeout=30)
            except Exception:
                continue
            for m in methods:
                if not m.get("is_static") or m.get("n_params", 0) == 0:
                    continue
                if not jdk_only_signature(m):
                    continue
                n_cand += 1
                try:
                    mutants = mutation.run_mutator(
                        java, m["method_statement"],
                        tmp / f"{proj}_{m['class_name']}_{m['method_name']}_{n_cand}",
                        timeout=30)
                except Exception:
                    continue
                if not mutants:
                    continue
                rows.append({
                    "project": proj, "class": m["class_name"], "method": m["method_name"],
                    "statement": m["method_statement"], "package": m["package_name"],
                    "raw_mutants": len(mutants),
                    "ops": dict(Counter(x["operator"] for x in mutants)),
                    "is_static": True,
                    "body_lines": m["method_body"].count("\n") + 1,
                    "test_import": "",
                    "return_type": m.get("return_type"),
                    "param_types": m.get("param_types", []),
                })
        print(f"   {proj}: {n_cand} JDK-only static candidates, "
              f"{sum(1 for r in rows if r['project'] == proj)} with >=1 mutant")
    return rows


def survey_project(proj: str, tmp: Path) -> list[dict]:
    rd = REPODATA / f"{proj}.json"
    if not rd.exists():
        print(f"   skip {proj}: no RepoData at {rd}", file=sys.stderr)
        return []
    entries = json.load(open(rd, encoding="utf-8"))
    root = REPOS / proj
    rows, seen = [], set()
    for e in entries:
        ut = e.get("Under_test_method") or {}
        cls, meth = ut.get("Class_name"), ut.get("Method_name")
        pkg, stmt = ut.get("packageName"), ut.get("Method_statement")
        if not all([cls, meth, pkg, stmt]) or (cls, meth, stmt) in seen:
            continue
        seen.add((cls, meth, stmt))
        focal = subject.focal_source_path(root, pkg, cls)
        if not focal.exists():
            continue
        try:
            manifest = mutation.run_mutator(
                focal, stmt, tmp / f"{proj}_{cls}_{meth}_{len(seen)}", timeout=30)
        except Exception:
            continue  # a method the mutator cannot parse is simply not a candidate
        if not manifest:
            continue
        body = ut.get("Method_body", "") or ""
        rows.append({
            "project": proj, "class": cls, "method": meth, "statement": stmt,
            "package": pkg, "raw_mutants": len(manifest),
            "ops": dict(Counter(m["operator"] for m in manifest)),
            "is_static": (" static " in body.split("{")[0]) if body else None,
            "body_lines": body.count("\n") + 1 if body else 0,
            "test_import": (e.get("Test_method") or {}).get("Test_import", ""),
        })
    return rows


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    out: list[dict] = []
    print(f"== F7 stage-1: raw mutation surface survey (source={SOURCE}) ==")
    if SOURCE == "d4j":
        out = survey_d4j(tmp)
    else:
        for proj in PROJECTS:
            rows = survey_project(proj, tmp)
            print(f"   {proj}: {len(rows)} focal methods with >=1 mutant")
            out.extend(rows)

    out.sort(key=lambda r: -r["raw_mutants"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")

    bands = [(1, 4, "trivial"), (5, 14, "low"), (15, 39, "INTERMEDIATE"), (40, 10 ** 6, "high")]
    print(f"\n   {len(out)} focal methods surveyed")
    for lo, hi, lbl in bands:
        n = sum(1 for r in out if lo <= r["raw_mutants"] <= hi)
        print(f"     {lbl:13s} {lo:3d}-{hi if hi < 10**6 else '+':>3}: {n:3d}")
    print(f"\n   -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
