#!/usr/bin/env python3
"""Provision F7's subject projects from Defects4J's repositories.

Defects4J is used here as a SOURCE OF WELL-FORMED JAVA PROJECTS, not as a
framework. Its own assets are deliberately unused: we have our own mutation
operator (so Major is not needed) and our own Maven harness (so its Ant runner
and `defects4j test` are not needed), and the experiment never consumes its real
faults -- it measures against synthetic mutants. So this bypasses the
`defects4j` CLI entirely, which also avoids `init.sh` downloading Major,
EvoSuite and Randoop for nothing.

What it does instead is clone each project from the bare repository at a PINNED
tag into the layout `sandbox.open_subject` already understands, so the harness
verified over F1-F6 runs on these subjects unchanged. Point the harness at them
with MUTAP_THIRDPARTY_ROOT.

Tags are pinned, never floating: a moving subject would silently invalidate a
frozen signal set. Each tag is chosen for JUnit 4 and a Java source level a JDK 8
toolchain accepts -- the projects' modern HEADs have moved to JUnit 5, which the
plain-JUnit4 shell does not target.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

D4J_REPOS = Path(os.environ.get("MUTAP_D4J_REPOS", "/opt/thirdparty/d4j/project_repos"))
#: Under out/ because the third-party mount is read-only and these checkouts
#: are regenerable working material, never versioned (FASE_0 §4).
DEST = Path(os.environ.get("MUTAP_D4J_DEST", "/opt/mutap/out/d4j_subjects"))

#: (subject name, bare repo, pinned tag, source root). The subject name is what
#: MUTAP_SUBJECT takes and what appears in every artifact.
PROJECTS = [
    # commons-lang 3.8.1 (2018): JUnit 4, source 1.7. StringUtils / CharUtils /
    # BooleanUtils / NumberUtils are static methods over String and primitives --
    # the profile that survived F7's local screening, where the only two admitted
    # subjects were both from Zappos's `Strings`.
    ("commons-lang_3_8_1", "commons-lang.git", "LANG_3_8_1", "src/main/java"),
    # commons-codec 1.11 (2017): JUnit 4. Encoders over String/byte[].
    ("commons-codec_1_11", "commons-codec.git", "commons-codec-1.11", "src/main/java"),
    # commons-csv 1.5 (2017): JUnit 4. Smaller, parser-shaped.
    ("commons-csv_1_5", "commons-csv.git", "csv-1.5-RC1", "src/main/java"),
    # commons-cli 1.4 (2017): JUnit 4. Option parsing over String[].
    ("commons-cli_1_4", "commons-cli.git", "cli-1.4", "src/main/java"),
]


#: The bare repositories are owned by the host user while the container runs as
#: root, which git refuses as "dubious ownership". Scoped to each invocation
#: rather than set globally, so nothing outside this provisioning is affected.
def _git(args: list, cwd: "Path | None" = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-c", "safe.directory=*", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    )


def clone_at_tag(repo: Path, tag: str, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _git(["clone", "-q", "--no-checkout", str(repo), str(dest)])
    _git(["-c", "advice.detachedHead=false", "checkout", "-q", tag], cwd=dest)
    # The clone's own .git is dead weight from here on: the sandbox git-inits its
    # ephemeral copy, and keeping this one would nest a foreign repo inside it.
    shutil.rmtree(dest / ".git", ignore_errors=True)


def resolved_commit(repo: Path, tag: str) -> str:
    return _git(["rev-parse", f"{tag}^{{commit}}"], cwd=repo).stdout.strip()


def main() -> int:
    if not D4J_REPOS.is_dir():
        print(f"ERROR: Defects4J repositories not found at {D4J_REPOS}.", file=sys.stderr)
        print("       Run project_repos/get_repos.sh in your Defects4J checkout, and mount",
              file=sys.stderr)
        print("       it at that path (see docker-compose.yml).", file=sys.stderr)
        return 1

    print(f"== Provisioning F7 subjects from {D4J_REPOS} ==")
    manifest = []
    for name, repo_dir, tag, src_root in PROJECTS:
        repo = D4J_REPOS / repo_dir
        if not repo.is_dir():
            print(f"   SKIP {name}: {repo} missing")
            continue
        dest = DEST / name
        sha = resolved_commit(repo, tag)
        clone_at_tag(repo, tag, dest)
        n_src = len(list((dest / src_root).rglob("*.java"))) if (dest / src_root).is_dir() else 0
        n_test = len(list((dest / "src/test/java").rglob("*.java"))) if (dest / "src/test/java").is_dir() else 0
        print(f"   {name:26s} {tag:22s} {sha[:10]}  {n_src:4d} main / {n_test:4d} test sources")
        manifest.append({
            "subject": name, "repo": repo_dir, "tag": tag, "commit": sha,
            "source_root": src_root, "n_main_sources": n_src,
            "n_own_test_sources": n_test,
        })

    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "provision_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n   {len(manifest)} subjects -> {DEST}")
    print("   The projects ship their own test suites; the sandbox strips src/test/java so the")
    print("   injected suite is the only test source, as the harness has required since F0.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
