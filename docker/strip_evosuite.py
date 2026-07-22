#!/usr/bin/env python3
"""Remove EvoSuite and JUnit5/Jupiter dependencies/plugins from a subject's pom
(sandbox copy only).

We inject a plain JUnit4 test into an empty `src/test` and never use EvoSuite or
JUnit5. Two independent problems otherwise block an offline build:
  - evosuite-standalone-runtime is not on Maven Central at all (confirmed in F0,
    see FASE_0_ENTORNO.md §8.3).
  - a co-declared junit-jupiter-api dependency makes Surefire auto-detect the
    JUnit Platform provider (surefire-junit-platform) instead of the JUnit4
    provider, even though our test only uses JUnit4 annotations; that provider
    jar isn't cached offline either (confirmed in F1, see FASE_1_ARNES.md §10).
Both are declared-but-unused test-scope dependencies for validation approaches
this study doesn't use, so stripping them from the throwaway /work copy is safe.
Namespace-aware (Maven poms use a default xmlns) and idempotent.

Usage: strip_evosuite.py <path/to/pom.xml>
"""
import sys
from lxml import etree

STRIP_SUBSTRINGS = ("evosuite", "junit-jupiter")


def strip(pom_path: str) -> int:
    tree = etree.parse(pom_path)
    root = tree.getroot()
    default_ns = root.nsmap.get(None, "")

    def q(tag: str) -> str:
        return f"{{{default_ns}}}{tag}" if default_ns else tag

    removed = 0
    for tag in ("dependency", "plugin"):
        for el in list(root.iter(q(tag))):
            aid = el.find(q("artifactId"))
            artifact = (aid.text or "").lower() if aid is not None else ""
            if any(s in artifact for s in STRIP_SUBSTRINGS):
                el.getparent().remove(el)
                removed += 1

    tree.write(pom_path, xml_declaration=True, encoding="UTF-8")
    return removed


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: strip_evosuite.py <pom.xml>")
    n = strip(sys.argv[1])
    print(f"stripped {n} element(s) ({', '.join(STRIP_SUBSTRINGS)}) from {sys.argv[1]}")
