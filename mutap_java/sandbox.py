"""Ephemeral workspace: copies a read-only-mounted subject into /work, strips the
EvoSuite dependency (not on Maven Central; unused since we inject a plain JUnit
shell -- see docker/strip_evosuite.py and FASE_0_ENTORNO.md §8.3), and wraps it in
a throwaway git sandbox for transactional reset.

Programmatic counterpart of docker/bootstrap.sh, reused by later harness
operations (compile/test cycles here in F1; mutant swaps in F2+). Behavioral
reference: ChatTester's git-sandbox pattern (`git add/commit` before, `git
restore . && git clean -fd` after -- InitialPhrase_Experiment.py / ChatGptTester.py).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DEFAULT_THIRDPARTY_ROOT = Path("/opt/thirdparty/ChatTester/Repos")
DEFAULT_WORK_ROOT = Path("/work/Repos")
DEFAULT_STRIP_SCRIPT = Path("/opt/mutap/docker/strip_evosuite.py")


def thirdparty_root() -> Path:
    return Path(os.environ.get("MUTAP_THIRDPARTY_ROOT", str(DEFAULT_THIRDPARTY_ROOT)))


def work_root() -> Path:
    return Path(os.environ.get("MUTAP_WORK_ROOT", str(DEFAULT_WORK_ROOT)))


def strip_script() -> Path:
    return Path(os.environ.get("MUTAP_STRIP_SCRIPT", str(DEFAULT_STRIP_SCRIPT)))


class Workspace:
    """A sandboxed copy of one subject, rooted at `root` (e.g. /work/Repos/<subject>)."""

    def __init__(self, subject: str, root: Path) -> None:
        self.subject = subject
        self.root = root

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", "-c", "user.email=sandbox@mutap", "-c", "user.name=sandbox", *args],
            cwd=self.root, check=False, capture_output=True, text=True,
        )

    def commit(self, message: str) -> None:
        self._git("add", "-A")
        self._git("commit", "-q", "-m", message)

    def reset(self) -> None:
        """Discard uncommitted changes (injected tests, mutant swaps) back to the
        last sandbox commit -- the transactional reset point ChatTester relies on."""
        self._git("restore", ".")
        self._git("clean", "-fdq")


@contextmanager
def open_subject(
    subject: str,
    source_root: Path | None = None,
    dest_root: Path | None = None,
) -> Iterator[Workspace]:
    """Copy `subject` into an ephemeral /work sandbox, strip EvoSuite, git-init a
    reset point, yield a Workspace, then discard the whole copy on exit. The
    read-only mounted source is never touched.
    """
    src = (source_root or thirdparty_root()) / subject
    if not src.is_dir():
        raise FileNotFoundError(
            f"subject not found at {src} (check the ChatTester bind mount / subject name)"
        )

    dst = (dest_root or work_root()) / subject
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)

    pom = dst / "pom.xml"
    strip = strip_script()
    if pom.exists() and strip.exists():
        subprocess.run(
            ["python3", str(strip), str(pom)], check=True, capture_output=True, text=True
        )

    # The harness has required since F0 that the injected suite be the only test
    # source (R4): `mvn test-compile` must not drag in a project's own tests, and
    # `-Dtest=<OurClass>` only narrows execution, not compilation. That held for
    # free on the ChatTester subjects, whose src/test is empty -- but F7's
    # subjects come from real project checkouts that ship full suites (174 test
    # files in commons-lang alone), so the requirement is now enforced instead of
    # inherited. Only the ephemeral copy is touched; the source is read-only.
    own_tests = dst / "src" / "test" / "java"
    if own_tests.is_dir():
        shutil.rmtree(own_tests)
    own_tests.mkdir(parents=True, exist_ok=True)

    ws = Workspace(subject, dst)
    subprocess.run(["git", "init", "-q"], cwd=dst, check=True)
    ws.commit("sandbox baseline")

    try:
        yield ws
    finally:
        shutil.rmtree(dst, ignore_errors=True)
