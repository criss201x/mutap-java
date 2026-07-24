"""LLM facade — the single point of contact with the model.

Model choice is deferred by design (models change through obsolescence), so the
provider is selected purely by environment variables and never hardcoded in the
logic. Phase 0 ships a deterministic `FixtureLLM` double so the whole harness can
be built and verified with no real model and no cost. See FASE_0_ENTORNO.md §5.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol, runtime_checkable

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@runtime_checkable
class LLM(Protocol):
    """Everything the orchestrator needs from a model: one text completion."""

    def complete(self, system: str, user: str) -> str: ...


class FixtureLLM:
    """Deterministic LLM double: returns canned Java test methods from `fixtures/`.

    Selection order (deterministic given the same inputs and fixture set):
      1. ``MUTAP_FIXTURE`` env → ``fixtures/<name>.java`` (explicit, for scripted runs).
      2. keyword routing: the first fixture whose stem (e.g. ``isNumber``) appears in
         the user prompt — mimics "generate a test for this focal method".
      3. ``fixtures/default.java`` fallback.
    """

    def __init__(self, fixtures_dir: "str | os.PathLike[str] | None" = None) -> None:
        self.dir = Path(fixtures_dir or os.environ.get("MUTAP_FIXTURES_DIR", FIXTURES_DIR))

    def _read(self, name: str) -> "str | None":
        p = self.dir / f"{name}.java"
        return p.read_text(encoding="utf-8") if p.exists() else None

    def complete(self, system: str, user: str) -> str:
        override = os.environ.get("MUTAP_FIXTURE")
        if override:
            text = self._read(override)
            if text is None:
                raise FileNotFoundError(f"fixture '{override}.java' not found in {self.dir}")
            return text

        for cand in sorted(self.dir.glob("*.java")):
            if cand.stem == "default":
                continue
            if cand.stem.lower() in user.lower():
                return cand.read_text(encoding="utf-8")

        default = self._read("default")
        if default is None:
            raise FileNotFoundError(
                f"no matching fixture and no 'default.java' in {self.dir}"
            )
        return default


class ScriptedLLM:
    """Deterministic multi-turn double for the F4 loop: unlike FixtureLLM (which
    always returns the same fixture for a given keyword), this returns a
    DIFFERENT scripted answer per round, keyed by a substring of the prompt --
    the augmented prompt contains the surviving mutant's mutated source verbatim,
    so keying on that text routes each round to its intended answer. This lets the
    whole loop (and verification pattern 3: successive rounds strengthen the
    suite) be built and gated with no real model. See FASE_4_BUCLE.md §7.
    """

    def __init__(self, routes: "list[tuple[str, str]]", fallback: str) -> None:
        # routes: (substring-to-match-in-prompt, response). First match wins.
        self.routes = routes
        self.fallback = fallback

    def complete(self, system: str, user: str) -> str:
        for needle, response in self.routes:
            if needle in user:
                return response
        return self.fallback


class _DeferredAdapter:
    """Placeholder for a real provider. Wiring a concrete SDK is a later, env-selected
    step; the point is that swapping models never touches the orchestrator logic."""

    def __init__(self, provider: str) -> None:
        self.provider = provider

    def complete(self, system: str, user: str) -> str:
        raise NotImplementedError(
            f"LLM provider '{self.provider}' is not wired yet. Model choice is "
            f"deferred; use LLM_PROVIDER=fixture, or add the provider's adapter here."
        )


def make_llm() -> LLM:
    """Resolve the LLM from the environment. Defaults to the fixture double."""
    provider = os.environ.get("LLM_PROVIDER", "fixture").strip().lower()
    if provider == "fixture":
        return FixtureLLM()
    if provider in {"openai", "anthropic", "local"}:
        return _DeferredAdapter(provider)
    raise ValueError(
        f"unknown LLM_PROVIDER='{provider}' (use: fixture|openai|anthropic|local)"
    )
