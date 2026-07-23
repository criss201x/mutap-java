"""Generates and freezes the signal set for one focal method.

Invokes the Java mutator (java_tools/target/mutator.jar), dedups mutants whose
full mutated source is byte-identical (two operators can occasionally collide),
filters out mutants that fail to compile -- a real step in Java, unlike MuTAP's
Python where every MutPy mutant is directly "executable" (see
docs/INFORME_ANALISIS_MuTAP.md §11.3) -- and writes the frozen `signal_set.json`.

Once written, the signal set is never regenerated: F4's rounds are measured
against the exact same mutants so kill sets are comparable round to round
(verification pattern 3, PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md §9).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import maven
from mutap_java.sandbox import Workspace

DEFAULT_MUTATOR_JAR = Path("/opt/mutap/mutap_java/java_tools/target/mutator.jar")


def mutator_jar() -> Path:
    return Path(os.environ.get("MUTAP_MUTATOR_JAR", str(DEFAULT_MUTATOR_JAR)))


def run_mutator(focal_java: Path, method_name: str, out_dir: Path, timeout: int = 60) -> list[dict]:
    """Invoke the Java mutator; returns its JSON manifest (one dict per mutant,
    NOT yet deduped or compile-filtered).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["java", "-jar", str(mutator_jar()), str(focal_java), method_name, str(out_dir)],
        capture_output=True, text=True, timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"mutator failed (rc={proc.returncode}): {proc.stderr}")
    return json.loads(proc.stdout)


def dedup(manifest: list[dict], mutants_dir: Path) -> list[dict]:
    """Drop mutants whose mutated .java is byte-identical to one already kept."""
    seen: set[str] = set()
    kept: list[dict] = []
    for entry in manifest:
        content = (mutants_dir / entry["file"]).read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        kept.append(entry)
    return kept


def filter_stillborn(
    ws: Workspace, mutants_dir: Path, manifest: list[dict], focal_path: Path, out_dir: Path
) -> list[dict]:
    """Swap each candidate onto the focal class, run `mvn test-compile` only
    (cheap: no test execution needed just to know if it compiles), and record
    `compiles`. The sandbox is reset after every attempt.
    """
    checked: list[dict] = []
    for entry in manifest:
        mutant_src = (mutants_dir / entry["file"]).read_bytes()
        focal_path.write_bytes(mutant_src)

        scen_dir = out_dir / "stillborn_check" / entry["id"]
        compiled, _log = maven.compile_only(ws.root, scen_dir)

        checked_entry = dict(entry)
        checked_entry["compiles"] = compiled
        checked.append(checked_entry)

        ws.reset()

    return checked


def build_signal_set(
    subject: str, focal_class_fqn: str, method_statement: str,
    checked_manifest: list[dict], mutants_dir: Path,
) -> dict:
    kept = [e for e in checked_manifest if e.get("compiles", False)]
    return {
        "subject": subject,
        "focal_class": focal_class_fqn,
        "focal_method": method_statement,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mutator_version": "v1",
        "mutants_dir": str(mutants_dir),
        "total_generated": len(checked_manifest),
        "total_stillborn": len(checked_manifest) - len(kept),
        "mutants": kept,
    }
