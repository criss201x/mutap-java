#!/usr/bin/env python3
"""The F6 critic agent: context construction, JSON parsing, and -- most
importantly -- the ISOLATION TRIPWIRE that mechanically enforces condition C's
barrier (FASE_6_ABLACION_ABC.md §3.1/§6.1). Host-only, no Maven, no network."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java import critic_agent  # noqa: E402

# Modules whose data would collapse C into a variant of B: anything carrying
# execution outcomes or mutation information.
FORBIDDEN_IMPORTS = {
    "mutation", "mutation_score", "surefire", "maven", "sandbox",
    "behavior_repair", "measure_suite", "orchestrator",
    # F7: the signal/evaluation split. The critic must not be able to learn
    # which mutants are reserved -- that would be a subtler form of the leak the
    # barrier exists to prevent (FASE_7 §6).
    "partition",
}


def _imported_module_names(py_file: Path) -> set:
    """Every module name the file imports, as written (last component only, so
    `from mutap_java import maven` and `import mutap_java.maven` both surface)."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"))
    names: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.update(alias.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.update(node.module.split("."))
            for alias in node.names:
                names.add(alias.name)
    return names


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    # --- THE BARRIER: critic_agent must not be able to see execution/mutation data ---
    agent_src = Path(critic_agent.__file__)
    agent_imports = _imported_module_names(agent_src)
    leaked = agent_imports & FORBIDDEN_IMPORTS
    check(
        f"critic_agent.py imports nothing execution/mutation-related (leaked: {sorted(leaked)})",
        not leaked,
    )

    # Same tripwire on the loop: it may drive the trunk, but must not measure.
    loop_src = agent_src.parent / "critic_loop.py"
    loop_imports = _imported_module_names(loop_src)
    check(
        "critic_loop.py does not import mutation/mutation_score/partition "
        "(measurement and the reserved half are both post-hoc)",
        not (loop_imports & {"mutation", "mutation_score", "partition"}),
    )

    # --- build_critic_context: only its three arguments reach the prompt ---
    ctx = critic_agent.build_critic_context(
        focal_method_source="public static boolean isNumber(String s) { return true; }",
        focal_method_signature="isNumber(String s)",
        current_assertions="assertTrue(Strings.isNumber(\"1\"));",
    )
    check("context contains the focal source", "isNumber(String s)" in ctx)
    check("context contains the current assertions", 'assertTrue(Strings.isNumber("1"));' in ctx)
    check("context leaves no unsubstituted placeholder", "{focal_method_source}" not in ctx)
    check("context names the three required dimensions",
          all(d in ctx for d in critic_agent.DIMENSIONS))

    # A template with literal braces must not break substitution (str.format would).
    ctx_braces = critic_agent.build_critic_context(
        focal_method_source="String toString(Map m) { return \"{}\"; }",
        focal_method_signature="toString(Map m)",
        current_assertions='assertEquals("{}", MapUtils.toString(m));',
    )
    check("literal braces in the inputs survive substitution", '"{}"' in ctx_braces)

    # --- prompt freezing ---
    check("prompt version is v1", critic_agent.PROMPT_VERSION == "v1")
    sha = critic_agent.prompt_sha256()
    check("prompt sha256 is a stable 64-hex digest",
          len(sha) == 64 and sha == critic_agent.prompt_sha256())

    # --- parse_assessment: happy path ---
    raw = """{"assessment": [
      {"dimension": "edge_case", "issue": "no empty string",
       "new_or_revised_assertion": "assertFalse(Strings.isNumber(\\"\\"))"},
      {"dimension": "postcondition", "issue": "no negative",
       "new_or_revised_assertion": "assertTrue(Strings.isNumber(\\"-1\\"));"}
    ]}"""
    a = critic_agent.parse_assessment(raw)
    check("parses two proposals", len(a.proposals) == 2)
    check("adds the missing semicolon", a.proposals[0].assertion.endswith(";"))
    check("keeps an existing semicolon without doubling it",
          a.proposals[1].assertion.endswith(");") and not a.proposals[1].assertion.endswith(";;"))
    check("keeps the dimension", a.proposals[0].dimension == "edge_case")
    check("not empty", not a.is_empty)

    # --- parse_assessment: empty assessment is the natural stop ---
    empty = critic_agent.parse_assessment('{"assessment": []}')
    check("empty assessment parses and is empty", empty.is_empty and not empty.rejected)

    # --- parse_assessment: unusable entries are rejected, not silently kept ---
    junk = """{"assessment": [
      {"dimension": "edge_case", "issue": "x", "new_or_revised_assertion": ""},
      {"dimension": "edge_case", "issue": "y", "new_or_revised_assertion": "int x = 1;"},
      {"dimension": "edge_case", "issue": "z",
       "new_or_revised_assertion": "@Test public void t() { assertTrue(true); }"},
      {"dimension": "edge_case", "issue": "ok",
       "new_or_revised_assertion": "assertTrue(Strings.isNumber(\\"5\\"));"}
    ]}"""
    j = critic_agent.parse_assessment(junk)
    check("keeps only the usable assertion", len(j.proposals) == 1)
    check("records the three rejects for the audit", len(j.rejected) == 3)

    # A multi-statement proposal with setup is allowed (the splitter handles prefixes).
    multi = critic_agent.parse_assessment(
        '{"assessment": [{"dimension": "edge_case", "issue": "map",'
        ' "new_or_revised_assertion": "Map<String,String> m = new HashMap<String,String>();'
        ' assertEquals(\\"{}\\", MapUtils.toString(m));"}]}'
    )
    check("allows a setup statement before the assert", len(multi.proposals) == 1)

    # --- parse_assessment: malformed input raises, never masquerades as "no proposals" ---
    for bad, why in [("not json at all", "invalid JSON"), ('{"foo": 1}', "missing key"),
                     ('{"assessment": "nope"}', "not a list")]:
        try:
            critic_agent.parse_assessment(bad)
            ok = False
        except ValueError:
            ok = True
        check(f"raises ValueError on {why}", ok)

    # --- wrap_as_test_method ---
    method = critic_agent.wrap_as_test_method(a.proposals, "test_critic_round_1")
    check("wraps into a @Test method", method.startswith("@Test"))
    check("uses the given method name", "public void test_critic_round_1()" in method)
    check("contains every proposed assertion",
          all(p.assertion in method for p in a.proposals))
    check("braces are balanced", method.count("{") == method.count("}"))

    # --- schema shape (what the provider constrains decoding with) ---
    sch = critic_agent.ASSESSMENT_SCHEMA
    check("schema requires 'assessment'", sch["required"] == ["assessment"])
    check("schema constrains dimension to the three declared ones",
          sch["properties"]["assessment"]["items"]["properties"]["dimension"]["enum"]
          == list(critic_agent.DIMENSIONS))

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    print(f"test_critic_agent: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
