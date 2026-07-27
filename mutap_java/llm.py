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


@runtime_checkable
class StructuredLLM(Protocol):
    """Extra capability the F6 critic needs: a completion constrained to a JSON
    schema. Kept as a SEPARATE protocol so `complete()` and every existing caller
    (the whole B pipeline) are untouched -- a provider that can't do structured
    output still satisfies `LLM` and still runs B. See FASE_6_ABLACION_ABC.md §3.3.
    """

    def complete_structured(self, system: str, user: str, schema: dict) -> str: ...


class LoggingLLM:
    """Transparent wrapper: logs every `.complete()` call (prompt, response,
    wall-clock time) to a JSONL file, then delegates to `inner`. The wrapped
    object's contract is unchanged, so orchestrator.py needs no awareness that
    logging is happening -- wrap once at construction time (gate_f4.py,
    run_experiment.py) and every call site (initial prompt, augmented prompt,
    and the compile-repair re-prompts, which previously weren't persisted
    anywhere at all) gets covered automatically, with no per-call-site
    bookkeeping in the orchestrator.
    """

    def __init__(self, inner: LLM, log_path: "str | Path") -> None:
        self.inner = inner
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._call_index = 0

    def _logged(self, kind: str, system: str, user: str, call) -> str:
        import json
        import time
        from datetime import datetime, timezone

        self._call_index += 1
        idx = self._call_index
        t0 = time.monotonic()
        response: "str | None" = None
        error: "str | None" = None
        try:
            response = call()
            return response
        except Exception as e:  # noqa: BLE001 -- log the failure, then re-raise unchanged
            error = str(e)
            raise
        finally:
            elapsed = time.monotonic() - t0
            record = {
                "call_index": idx,
                "kind": kind,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "elapsed_seconds": round(elapsed, 3),
                "system": system,
                "prompt": user,
                "response": response,
                "error": error,
            }
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")

    def complete(self, system: str, user: str) -> str:
        return self._logged("text", system, user, lambda: self.inner.complete(system, user))

    def complete_structured(self, system: str, user: str, schema: dict) -> str:
        """Delegates to the wrapped model's structured mode (F6's critic), logged
        in the same JSONL with kind="structured". Raises if the wrapped provider
        lacks the capability rather than silently falling back to unconstrained
        text, which would defeat the point of asking for a schema."""
        inner = self.inner
        if not hasattr(inner, "complete_structured"):
            raise TypeError(
                f"{type(inner).__name__} does not support structured output "
                f"(needed by the F6 critic); use a provider that implements "
                f"complete_structured (e.g. OllamaLLM)."
            )
        return self._logged(
            "structured", system, user, lambda: inner.complete_structured(system, user, schema)
        )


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


class ScriptedCritic:
    """Deterministic double for the F6 critic loop: `complete()` delegates to an
    inner LLM (the initial generation and any compile-repair re-prompts are plain
    text, exactly as in B), while `complete_structured()` replays canned JSON
    assessments in order -- one per round -- and then returns an empty assessment
    forever, which is the loop's natural CRITIC_NO_PROPOSALS stop.

    Keyed by call order rather than by prompt substring (ScriptedLLM's approach):
    the critic's prompt changes every round only through the accumulated
    assertions, so ordering is the honest key here. See FASE_6_ABLACION_ABC.md §6.2.
    """

    EMPTY = '{"assessment": []}'

    def __init__(self, inner: LLM, assessments: "list[str]") -> None:
        self.inner = inner
        self.assessments = list(assessments)
        self.structured_calls = 0

    def complete(self, system: str, user: str) -> str:
        return self.inner.complete(system, user)

    def complete_structured(self, system: str, user: str, schema: dict) -> str:
        i = self.structured_calls
        self.structured_calls += 1
        return self.assessments[i] if i < len(self.assessments) else self.EMPTY


class OllamaLLM:
    """Real local model via Ollama's HTTP API (LLM_PROVIDER=local). Model choice
    is just a string resolved at request time (LLM_MODEL) -- swapping
    qwen2.5-coder:14b for :7b or a different family entirely never touches this
    class, only the env var. See docs/DECISION_MODELO_LLM.md for the model
    selection and docker-compose.yml for the connectivity design (host-native
    Ollama reached via network_mode: host, or the containerized alternative).

    Uses stdlib `urllib` only -- one JSON POST call doesn't justify a new
    dependency.
    """

    def __init__(self, base_url: str, model: str, temperature: float = 0.0, timeout: int = 120) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def _chat(self, system: str, user: str, fmt: "dict | None") -> str:
        import json
        import urllib.error
        import urllib.request

        body_dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if fmt is not None:
            body_dict["format"] = fmt

        payload = json.dumps(body_dict).encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise RuntimeError(
                f"could not reach Ollama at {self.base_url} (model={self.model}): {e}. "
                f"Is the host's `ollama serve` running? See docs/DECISION_MODELO_LLM.md."
            ) from e
        return body["message"]["content"]

    def complete(self, system: str, user: str) -> str:
        return self._chat(system, user, fmt=None)

    def complete_structured(self, system: str, user: str, schema: dict) -> str:
        """Constrained decoding via Ollama's `format` parameter (a JSON schema).
        The response content is then a JSON document, so no regex extraction is
        needed -- deliberately NOT the fenced-code-block scraping the B pipeline
        inherited from the 2023-era sources, which docs/INFORME_EVIDENCIA.md §7
        flagged as an identified-but-unadopted improvement. F6's critic is new
        code with no fidelity debt, so it starts structured (D6.4)."""
        return self._chat(system, user, fmt=schema)


class _DeferredAdapter:
    """Placeholder for a hosted-API provider (OpenAI/Anthropic/...). Wiring a
    concrete SDK is a later, env-selected step; the point is that swapping
    providers never touches the orchestrator logic."""

    def __init__(self, provider: str) -> None:
        self.provider = provider

    def complete(self, system: str, user: str) -> str:
        raise NotImplementedError(
            f"LLM provider '{self.provider}' is not wired yet. Model choice is "
            f"deferred; use LLM_PROVIDER=fixture or LLM_PROVIDER=local (Ollama), "
            f"or add this provider's adapter here."
        )


def make_llm() -> LLM:
    """Resolve the LLM from the environment. Defaults to the fixture double."""
    provider = os.environ.get("LLM_PROVIDER", "fixture").strip().lower()
    if provider == "fixture":
        return FixtureLLM()
    if provider == "local":
        model = os.environ.get("LLM_MODEL", "").strip()
        if not model:
            raise ValueError("LLM_MODEL must be set when LLM_PROVIDER=local (e.g. qwen2.5-coder:14b)")
        base_url = os.environ.get("LLM_BASE_URL", "http://localhost:11434")
        temperature = float(os.environ.get("LLM_TEMPERATURE", "0"))
        return OllamaLLM(base_url=base_url, model=model, temperature=temperature)
    if provider in {"openai", "anthropic"}:
        return _DeferredAdapter(provider)
    raise ValueError(
        f"unknown LLM_PROVIDER='{provider}' (use: fixture|local|openai|anthropic)"
    )
