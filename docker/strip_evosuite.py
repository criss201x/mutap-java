#!/usr/bin/env python3
"""Remove EvoSuite dependencies/plugins from a subject's pom (sandbox copy only).

We inject a plain JUnit test into an empty `src/test` and never use the EvoSuite
runtime; its artifacts (e.g. evosuite-standalone-runtime) are not on Maven Central,
so leaving them declared blocks dependency resolution for the whole build. Stripping
them from the throwaway /work copy lets `mvn test` resolve only what our test needs
(junit). Namespace-aware (Maven poms use a default xmlns) and idempotent.

Usage: strip_evosuite.py <path/to/pom.xml>
"""
import sys
from lxml import etree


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
            if aid is not None and "evosuite" in (aid.text or "").lower():
                el.getparent().remove(el)
                removed += 1

    tree.write(pom_path, xml_declaration=True, encoding="UTF-8")
    return removed


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: strip_evosuite.py <pom.xml>")
    n = strip(sys.argv[1])
    print(f"stripped {n} evosuite element(s) from {sys.argv[1]}")
