"""Prompt templates for the augmentation loop (F4).

Faithful translation of MuTAP's prompts (docs/INFORME_ANALISIS_MuTAP.md §6 and
augmented_prompt.py) to a chat + Java setting:
  - the Codex-era completion trick (ending the prompt at `def test():\\n assert`
    to force the model to only complete assertions) is dropped -- it's
    counterproductive with a chat model (§10 of that report);
  - the augmented prompt keeps the Alg. 5 structure
    CONCAT(initial_prompt, IUT, INS3, surviving_mutant, INS4), and fixes the
    original's "pervious" typo (not load-bearing).

Pure string builders: no I/O, no LLM, host-testable.
"""
from __future__ import annotations


def _context(package_name: str, class_name: str, focal_method_body: str) -> str:
    return (
        f"# Class under test\n"
        f"package {package_name};\n"
        f"public class {class_name} {{\n"
        f"    // ... other members omitted ...\n"
        f"}}\n\n"
        f"# Focal method\n"
        f"{focal_method_body}\n"
    )


_ASSERT_INSTRUCTION = (
    "Use only JUnit 4 assertions (assertTrue/assertFalse/assertEquals). "
    "Return only the test method body (a single @Test method), enclosed in ``` ```."
)


def initial_prompt(package_name: str, class_name: str, method_statement: str, focal_method_body: str) -> str:
    return (
        _context(package_name, class_name, focal_method_body)
        + f"\n# Instruction\n"
        + f"Write a JUnit 4 test method for `{method_statement}`. {_ASSERT_INSTRUCTION}\n"
    )


def augmented_prompt(
    package_name: str,
    class_name: str,
    method_statement: str,
    focal_method_body: str,
    current_test_method: str,
    mutated_method_src: str,
) -> str:
    """`mutated_method_src` is the surviving mutant's focal method, verbatim from
    signal_set.json (the mutator emits it since F2, for exactly this use). It is a
    MUTATED version -- the model is asked to write a test that tells it apart from
    the original focal method shown above (which is NOT mutated)."""
    return (
        _context(package_name, class_name, focal_method_body)
        + f"\n# Current test method\n{current_test_method}\n"
        + f"\n# Instruction\n"
        + "The previous test method cannot detect the change in the following code "
        + "snippet (a mutated version of the focal method):\n"
        + f"```java\n{mutated_method_src}\n```\n"
        + "Generate a NEW JUnit 4 test method that detects the fault: it must fail "
        + "on the mutated version and pass on the original focal method. "
        + _ASSERT_INSTRUCTION + "\n"
    )
