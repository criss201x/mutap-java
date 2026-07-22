"""Plain JUnit4 test shell: renders a minimal test class sharing the focal
method's package (so no import of the focal class is needed) with a //TOFILL
marker for injected @Test methods.

Replaces ChatTester's EvoSuite-based TestCodeShell (`@RunWith(EvoRunner.class)`
scaffolding) -- decision R4 in PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md §2/§11: F0
confirmed `src/test/java` is empty in the pristine subjects, so this shell is the
sole source of test compilation, with zero collision risk against the project's
own EvoSuite-generated tests (which live in sibling `_evosuite-tests` dirs, never
inside the project itself).
"""
from __future__ import annotations

TOFILL_MARKER = "//TOFILL"


def render_shell(package_name: str, class_name: str, extra_imports: str = "") -> str:
    """`class_name` is the generated test class's simple name, e.g. "StringsMutapTest"."""
    imports = "import org.junit.Test;\nimport static org.junit.Assert.*;\n"
    extra = extra_imports.strip()
    if extra:
        imports += extra + "\n"

    return (
        f"package {package_name};\n\n"
        f"{imports}\n"
        f"public class {class_name} {{\n"
        f"    {TOFILL_MARKER}\n"
        f"}}\n"
    )


def inject(shell: str, test_methods: str) -> str:
    if TOFILL_MARKER not in shell:
        raise ValueError(f"shell has no {TOFILL_MARKER} marker")
    return shell.replace(TOFILL_MARKER, test_methods.strip())


def test_class_name(focal_class_name: str) -> str:
    return f"{focal_class_name}MutapTest"
