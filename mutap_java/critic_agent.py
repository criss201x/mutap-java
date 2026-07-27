"""The F6 critic agent: a PURE function over (focal method, current assertions)
-> (proposed assertions), with no channel through which execution or mutation
data could reach it.

The isolation barrier of condition C is enforced here by ARCHITECTURE, not by
prompt discipline (FASE_6_ABLACION_ABC.md §3.1): `build_critic_context` can only
receive the three strings in its signature, and this module deliberately imports
NOTHING from the harness -- no `mutation`, `mutation_score`, `surefire`, `maven`,
`sandbox` or `behavior_repair`. A future attempt to feed the critic anything
derived from running or mutating code would therefore require changing a typed
signature, which is visible in review, rather than quietly enriching a prompt.
`tests/test_critic_agent.py` asserts that import list mechanically, so the
barrier is a test failure if it is ever crossed, not a comment.

What the critic legitimately sees: exactly what a human reviewer would see
reading the test file and the method under test -- the focal source and the text
of the current assertions (including their literals, which are state of the
suite). What it must never see: the PROVENANCE of those literals (which repair
action produced them, the expected/actual values observed at run time), any
verdict, and anything mutation-related.

Output is JSON constrained by a schema (D6.4), not prose scraped with a regex:
the fenced-code-block extraction the B pipeline inherited from the 2023-era
sources is exactly what docs/INFORME_EVIDENCIA.md §7 recorded as an
identified-but-unadopted improvement, and this module is new code with no
fidelity debt to those sources.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

PROMPT_VERSION = "v1"
PROMPT_PATH = Path(__file__).parent / f"critic_prompt_{PROMPT_VERSION}.txt"

SYSTEM_CRITIC = (
    "You are a meticulous reviewer of unit-test assertions. You reason about what "
    "a method is supposed to do and whether its assertions are sufficient."
)

DIMENSIONS = ("postcondition", "edge_case", "discriminative_strength")

#: Schema handed to the provider's constrained-decoding mode (Ollama's `format`).
ASSESSMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "assessment": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dimension": {"type": "string", "enum": list(DIMENSIONS)},
                    "issue": {"type": "string"},
                    "new_or_revised_assertion": {"type": "string"},
                },
                "required": ["dimension", "issue", "new_or_revised_assertion"],
            },
        }
    },
    "required": ["assessment"],
}


@dataclass(frozen=True)
class CriticProposal:
    dimension: str
    issue: str
    assertion: str  # a Java statement (or short statement sequence) ending in ';'

    def to_json(self) -> dict:
        return {"dimension": self.dimension, "issue": self.issue, "assertion": self.assertion}


@dataclass
class CriticAssessment:
    proposals: list[CriticProposal]
    rejected: list[dict]  # entries dropped as unusable, kept for the audit trail

    @property
    def is_empty(self) -> bool:
        return not self.proposals

    def to_json(self) -> dict:
        return {
            "proposals": [p.to_json() for p in self.proposals],
            "rejected": self.rejected,
        }


def prompt_template() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def prompt_sha256() -> str:
    """Recorded in every run's meta.json. Freezing the prompt and pinning its
    hash is what makes "the critic prompt was not edited mid-experiment" an
    auditable claim rather than a promise (FASE_6_ABLACION_ABC.md §3.2)."""
    return hashlib.sha256(PROMPT_PATH.read_bytes()).hexdigest()


def build_critic_context(
    focal_method_source: str,
    focal_method_signature: str,
    current_assertions: str,
) -> str:
    """The ONLY way to build the critic's user prompt. Its three parameters are
    the complete set of things the critic may know; there is deliberately no
    parameter for verdicts, observed values, repair actions or mutants."""
    # Placeholder substitution, not str.format: the template is Java-adjacent
    # prose and a future version may contain literal braces, which format()
    # would choke on.
    text = prompt_template()
    for placeholder, value in (
        ("{focal_method_signature}", focal_method_signature.strip()),
        ("{focal_method_source}", focal_method_source.strip()),
        ("{current_assertions}", current_assertions.strip()),
    ):
        text = text.replace(placeholder, value)
    return text


def _usable_assertion(raw: str) -> "str | None":
    """Normalise a proposed assertion, or None if it cannot be used as one.

    Permissive on purpose: a proposal may legitimately need a setup statement
    before the assert (e.g. building a Map for MapUtils.toString), and the
    downstream AssertionSplitter already handles prefix statements. What is
    rejected is what cannot be spliced into a method body at all -- empty text,
    or a whole @Test method returned instead of a statement.
    """
    text = raw.strip()
    if not text:
        return None
    if "@Test" in text:
        return None
    if "assert" not in text:
        return None
    if not text.endswith(";"):
        text += ";"
    return text


def parse_assessment(raw_json: str) -> CriticAssessment:
    """Parse the model's constrained JSON. Raises ValueError on malformed input:
    the loop turns that into an explicit CRITIC_PARSE_ERROR stop rather than
    treating it as "no proposals", so a broken critic is visible in the results
    instead of masquerading as a satisfied one."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"critic response is not valid JSON: {e}") from e

    if not isinstance(data, dict) or "assessment" not in data:
        raise ValueError("critic response has no 'assessment' key")
    items = data["assessment"]
    if not isinstance(items, list):
        raise ValueError("'assessment' is not a list")

    proposals: list[CriticProposal] = []
    rejected: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            rejected.append({"raw": item, "reason": "not an object"})
            continue
        assertion = _usable_assertion(str(item.get("new_or_revised_assertion", "")))
        if assertion is None:
            rejected.append({"raw": item, "reason": "no usable assertion statement"})
            continue
        dimension = str(item.get("dimension", "")).strip() or "unspecified"
        proposals.append(
            CriticProposal(
                dimension=dimension,
                issue=str(item.get("issue", "")).strip(),
                assertion=assertion,
            )
        )
    return CriticAssessment(proposals=proposals, rejected=rejected)


def wrap_as_test_method(proposals: list[CriticProposal], method_name: str) -> str:
    """Render accepted proposals as one JUnit 4 @Test method, so the rest of the
    pipeline (compile-repair, behavior repair, the suite writer) receives exactly
    the same shape of input it receives in condition B."""
    body = "\n".join(f"    {p.assertion}" for p in proposals)
    return f"@Test\npublic void {method_name}() {{\n{body}\n}}"
