"""Two-phase Maven executor: test-compile then test, scoped to a single generated
test class via -Dtest, with a hard timeout and verdicts read from the process
return code plus the Surefire report -- never by grepping stdout for
"BUILD SUCCESS", and never via a global os.chdir (both are how the reference
implementation does it).

Behavioral reference: ChatTester's `adhoc_excute` / `Compile_Test_sub_unit`
(ChatTester/ExperimentCode/ChatGptTester.py). Reimplemented rather than imported:
see FASE_1_ARNES.md §2 (decision D1) -- that module imports torch/transformers at
module scope, which we don't want anywhere near a Maven-log parser, and it has no
timeout at all (MuTAP's own python subprocess used 10s; Maven needs far more).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from mutap_java.model import HarnessResult
from mutap_java.surefire import parse_surefire_report

DEFAULT_TIMEOUT = 120  # seconds -- Maven is slow; MuTAP's own subprocess used 10s for python

# Plugins bound to release/verify phases are irrelevant to `mvn test` and must not
# block or slow down the baseline (same skip set as docker/bootstrap.sh).
SKIP_FLAGS = [
    "-Dcheckstyle.skip=true",
    "-Denforcer.skip=true",
    "-Dgpg.skip=true",
    "-Dmaven.javadoc.skip=true",
]


def run(cmd: list[str], cwd: Path, timeout: int) -> tuple[int | None, str, str, bool]:
    """Run `cmd` in `cwd`. Returns (returncode, stdout, stderr, timed_out).
    returncode is None iff timed_out is True. Kept generic (not Maven-specific) so
    the timeout path is unit-testable without invoking Maven at all.
    """
    try:
        proc = subprocess.run(cmd, cwd=cwd, timeout=timeout, capture_output=True, text=True)
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
        return None, stdout, stderr, True


# Markers of "this exact artifact was never cached and we're offline" -- e.g. a
# Surefire test-provider jar (junit4 vs. junit-platform) that only gets resolved
# the first time a test of that kind actually runs, which F0's warm-up (on a
# pristine subject with an empty src/test) had no way to trigger. Confirmed in F1
# (see FASE_1_ARNES.md §8 RF1-4 / §10): resolved with a one-shot online retry so
# the artifact gets cached into the named m2-cache volume; every later run -- this
# subject or any other -- then stays fully offline.
_OFFLINE_BLOCKED_MARKERS = ("in offline mode", "Cannot access central")


def _run_mvn(
    args: list[str], cwd: Path, timeout: int, allow_online_fallback: bool = True
) -> tuple[int | None, str, str, bool]:
    rc, out, err, timed_out = run(["mvn", "-o", *args, *SKIP_FLAGS], cwd, timeout)
    if (
        not timed_out
        and rc != 0
        and allow_online_fallback
        and any(m in out or m in err for m in _OFFLINE_BLOCKED_MARKERS)
    ):
        rc, out, err, timed_out = run(["mvn", *args, *SKIP_FLAGS], cwd, timeout)
    return rc, out, err, timed_out


def _find_surefire_report(workspace_root: Path, test_class: str) -> Path | None:
    reports_dir = workspace_root / "target" / "surefire-reports"
    candidates = sorted(reports_dir.glob(f"TEST-*{test_class}.xml"))
    return candidates[0] if candidates else None


def compile_only(
    workspace_root: Path, out_dir: Path, timeout: int = DEFAULT_TIMEOUT
) -> tuple[bool, Path]:
    """Just `mvn test-compile` -- no test execution. Used by F2's stillborn filter
    (FASE_2_MUTANTES.md §4), where all we need to know is whether a candidate
    mutant compiles; running the full test phase for every discarded candidate
    would be wasted work.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    rc, out, err, timed_out = _run_mvn(["test-compile"], workspace_root, timeout)
    log = out_dir / "mvn-compile.log"
    log.write_text(out + "\n" + err, encoding="utf-8")
    return (not timed_out and rc == 0), log


def compile_and_test(
    workspace_root: Path,
    test_class: str,
    out_dir: Path,
    subject: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> HarnessResult:
    """Run `mvn test-compile` then, if it succeeds, `mvn test -Dtest=<test_class>`.
    Always writes the raw logs to `out_dir` regardless of outcome.
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    rc, out, err, timed_out = _run_mvn(["test-compile"], workspace_root, timeout)
    compile_log = out_dir / "mvn-compile.log"
    compile_log.write_text(out + "\n" + err, encoding="utf-8")

    if timed_out:
        return HarnessResult(
            subject=subject, test_class=test_class, compiled=False,
            compile_log=compile_log, infra_error="timeout",
        )

    if rc != 0:
        # A real compile failure of OUR test shows up as "COMPILATION ERROR" in the
        # log; anything else (missing deps, etc.) is infrastructure noise, not a
        # scientific verdict -- kept separate per the model.py contract.
        has_compile_error = "COMPILATION ERROR" in out or "COMPILATION ERROR" in err
        return HarnessResult(
            subject=subject, test_class=test_class, compiled=False,
            compile_log=compile_log,
            infra_error=None if has_compile_error else "mvn test-compile failed (non-compilation)",
        )

    rc, out, err, timed_out = _run_mvn(["test", f"-Dtest={test_class}"], workspace_root, timeout)
    test_log = out_dir / "mvn-test.log"
    test_log.write_text(out + "\n" + err, encoding="utf-8")

    if timed_out:
        return HarnessResult(
            subject=subject, test_class=test_class, compiled=True,
            compile_log=compile_log, test_log=test_log, infra_error="timeout",
        )

    report_path = _find_surefire_report(workspace_root, test_class)
    if report_path is None:
        return HarnessResult(
            subject=subject, test_class=test_class, compiled=True,
            compile_log=compile_log, test_log=test_log, infra_error="no surefire report",
        )

    # Keep the raw report alongside the logs -- auditability, and it's what F2+
    # will diff across mutant swaps / repair rounds.
    shutil.copy2(report_path, out_dir / report_path.name)

    testcases = parse_surefire_report(report_path, f"{test_class}.java")
    return HarnessResult(
        subject=subject, test_class=test_class, compiled=True,
        compile_log=compile_log, test_log=test_log, testcases=testcases,
    )
