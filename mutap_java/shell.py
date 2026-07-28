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

#: Standard-library types a generated test is likely to need. Their absence was
#: silently capping the experiment's subject pool: the shell used to import only
#: JUnit plus the focal method's own `Test_import` from RepoData, so a model that
#: wrote `new HashMap<...>()` produced "cannot find symbol: class HashMap" -- and
#: compile-repair CANNOT fix that, because the model only ever returns a method
#: body, never the import block. F7's screening found 9 of 12 candidate subjects
#: failing this way, all of them on java.util types, which made subjects look
#: impossible when it was the harness under-providing (FASE_7 §3.2).
#:
#: Listed explicitly rather than as `java.util.*` on purpose: a single-type
#: import wins over a wildcard, so these RESOLVE a clash with a subject whose own
#: Test_import pulls in something like java.awt.* (where `List` is ambiguous),
#: instead of creating one. Unused imports are legal Java and cost nothing.
DEFAULT_IMPORTS = [
    "java.util.List", "java.util.ArrayList", "java.util.LinkedList",
    "java.util.Map", "java.util.HashMap", "java.util.TreeMap", "java.util.AbstractMap",
    "java.util.Set", "java.util.HashSet", "java.util.TreeSet",
    "java.util.Collection", "java.util.Collections", "java.util.Arrays",
    "java.util.Iterator", "java.util.Comparator",
]


def render_shell(package_name: str, class_name: str, extra_imports: str = "") -> str:
    """`class_name` is the generated test class's simple name, e.g. "StringsMutapTest"."""
    imports = "import org.junit.Test;\nimport static org.junit.Assert.*;\n"
    extra = extra_imports.strip()
    # The subject's own imports go first so an explicit single-type import there
    # keeps precedence; duplicates of our defaults are dropped, since Java
    # rejects importing the same simple name twice from different packages.
    already = {line.strip().rstrip(";").split()[-1].rsplit(".", 1)[-1]
               for line in extra.splitlines() if line.strip().startswith("import ")}
    if extra:
        imports += extra + "\n"
    imports += "".join(f"import {fq};\n" for fq in DEFAULT_IMPORTS
                       if fq.rsplit(".", 1)[-1] not in already)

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
