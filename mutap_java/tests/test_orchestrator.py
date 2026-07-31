#!/usr/bin/env python3
"""Pure loop logic: survivor selection, stop conditions, and the monotonicity
predicates the F4 gate relies on. Host-only, no Maven (compuerta 8a)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mutap_java.orchestrator import (  # noqa: E402
    LoopState,
    StopReason,
    compile_repair,
    extract_method,
    has_strict_increase,
    is_monotonic_nondecreasing,
    killed_sets_are_nested,
    merge_imports,
    rename_test_method,
    repair_prompt,
    should_stop,
    split_imports,
)


def main() -> int:
    checks: list[tuple[str, bool]] = []

    def check(label: str, ok: bool) -> None:
        checks.append((label, ok))

    ids = ["m1", "m2", "m3", "m4"]

    # --- next_survivor: signal-set order, skips used ---
    st = LoopState(ids)
    st.set_verdicts(killed={"m1"}, survived={"m2", "m3"}, problematic={"m4"})
    check("next_survivor picks first survivor in order", st.next_survivor() == "m2")
    st.used.add("m2")
    check("next_survivor skips a used survivor", st.next_survivor() == "m3")
    st.used.add("m3")
    check("next_survivor -> None when all survivors used", st.next_survivor() is None)

    # --- ms ---
    st2 = LoopState(ids)
    st2.set_verdicts(killed={"m1"}, survived={"m2", "m3"}, problematic={"m4"})
    check("ms excludes problematic from denominator (1/3)", abs(st2.ms() - 1 / 3) < 1e-9)

    # --- should_stop ---
    st3 = LoopState(ids)
    st3.set_verdicts(killed={"m1"}, survived={"m2"}, problematic=set())
    check("should_stop: None while an unused survivor remains", should_stop(st3, 1, 10) is None)
    st3.used.add("m2")
    check("should_stop: NO_UNUSED_SURVIVORS on exhaustion", should_stop(st3, 2, 10) == StopReason.NO_UNUSED_SURVIVORS)

    st4 = LoopState(ids)
    st4.set_verdicts(killed=set(ids), survived=set(), problematic=set())
    check("should_stop: MS_100 when nothing survives", should_stop(st4, 1, 10) == StopReason.MS_100)

    st5 = LoopState(ids)
    st5.set_verdicts(killed={"m1"}, survived={"m2"}, problematic=set())
    check("should_stop: ROUND_BUDGET at r_max", should_stop(st5, 10, 10) == StopReason.ROUND_BUDGET)

    # --- monotonicity predicates ---
    check("monotonic: nondecreasing series accepted", is_monotonic_nondecreasing([0.74, 0.74, 0.78, 0.89]))
    check("monotonic: a decrease is rejected", not is_monotonic_nondecreasing([0.78, 0.74]))
    check("monotonic: None values ignored", is_monotonic_nondecreasing([None, 0.74, 0.78]))
    check("strict increase: present", has_strict_increase([0.74, 0.74, 0.78]))
    check("strict increase: flat series has none", not has_strict_increase([0.74, 0.74, 0.74]))

    check("killed nested: growing sets accepted", killed_sets_are_nested([["m1"], ["m1", "m2"], ["m1", "m2", "m3"]]))
    check("killed nested: a lost kill is rejected", not killed_sets_are_nested([["m1", "m2"], ["m1"]]))

    # --- compile_repair (fakes for compile_fn/reprompt_fn: no Maven) ---
    r = compile_repair("good", compile_fn=lambda t: (True, ""), reprompt_fn=lambda t, e: t)
    check("compile_repair: compiles first try -> attempts==1", r.test == "good" and r.attempts == 1 and r.last_error is None)

    # fails once (v0), then the re-prompt yields something that compiles (v1)
    seq = {"v0": (False, "cannot find symbol"), "v1": (True, "")}
    r = compile_repair("v0", compile_fn=lambda t: seq[t], reprompt_fn=lambda t, e: "v1", budget=2)
    check("compile_repair: fixed on the first re-prompt -> attempts==2", r.test == "v1" and r.attempts == 2)

    # never compiles: budget=2 means 3 tries, then None with the last error persisted
    calls = {"n": 0}
    def always_fail(t):
        calls["n"] += 1
        return (False, f"err#{calls['n']}")
    r = compile_repair("bad", compile_fn=always_fail, reprompt_fn=lambda t, e: "bad", budget=2)
    check("compile_repair: budget exhausted -> None", r.test is None)
    check("compile_repair: made budget+1 == 3 compile attempts", calls["n"] == 3 and r.attempts == 3)
    check("compile_repair: persists the last compiler error (D4.4 visibility)", r.last_error == "err#3")

    # --- extract_method / rename_test_method ---
    check("extract_method: strips ```java fences", extract_method("```java\n@Test void t(){}\n```") == "@Test void t(){}")
    check("extract_method: strips bare ``` fences", extract_method("```\n@Test void t(){}\n```") == "@Test void t(){}")
    check("extract_method: bare method passes through", extract_method("@Test void t(){}") == "@Test void t(){}")
    renamed = rename_test_method("@Test\npublic void seed() { assertTrue(true); }", "test_round_2")
    check("rename_test_method: renames the method identifier", "void test_round_2(" in renamed and "seed(" not in renamed)
    check("rename_test_method: leaves the body untouched", "assertTrue(true)" in renamed)

    # --- F7: compile-repair can now carry imports. Until this existed, "cannot
    # find symbol" was unrepairable -- the model only ever returned a method
    # body -- and it cost 7 of 14 candidate subjects in the first screening. ---
    body, imps = split_imports(
        "import java.util.Map;\nimport java.util.concurrent.ConcurrentHashMap;\n\n"
        "@Test\npublic void t() { Map<String,String> m = new ConcurrentHashMap<String,String>(); }")
    check("split_imports pulls out every import", len(imps) == 2)
    check("split_imports keeps the method body intact",
          body.startswith("@Test") and "ConcurrentHashMap<String,String>()" in body)
    check("split_imports leaves no import line in the body", "import " not in body)
    b2, i2 = split_imports("@Test\npublic void t() { assertTrue(true); }")
    check("split_imports on a plain method returns it unchanged with no imports",
          i2 == [] and b2.startswith("@Test"))
    check("split_imports handles static imports",
          split_imports("import static org.junit.Assert.*;\n@Test void t(){}")[1]
          == ["import static org.junit.Assert.*;"])

    # The real regression: asking for imports made the model answer with a whole
    # file, and the class declaration then got injected into the shell's //TOFILL.
    whole_file, wf_imports = split_imports(
        "import java.util.List;\nimport org.junit.Test;\n\n"
        "public class RulingMutapTest {\n\n    @Test\n    public void t() {\n"
        "        assertTrue(true);\n    }\n}")
    check("split_imports unwraps a whole-file answer down to its members",
          "class RulingMutapTest" not in whole_file and whole_file.strip().startswith("@Test"))
    check("unwrapping keeps the method intact", "assertTrue(true)" in whole_file)
    check("unwrapping keeps braces balanced",
          whole_file.count("{") == whole_file.count("}"))
    check("imports still harvested from a whole-file answer", len(wf_imports) == 2)
    check("a bare method is left alone by the unwrapper",
          split_imports("@Test\npublic void t() { assertTrue(true); }")[0].startswith("@Test"))

    merged = merge_imports("import org.junit.Test;\nimport java.util.List;",
                           ["import java.util.List;", "import java.util.Map;"])
    check("merge_imports keeps the subject's own imports first",
          merged.splitlines()[0] == "import org.junit.Test;")
    check("merge_imports adds the new one", "import java.util.Map;" in merged)
    check("merge_imports does not duplicate a simple name already present",
          merged.count("java.util.List") == 1)
    check("merge_imports drops a clashing simple name from another package",
          "java.awt.List" not in merge_imports("import java.util.List;", ["import java.awt.List;"]))
    check("merge_imports tolerates an empty base",
          merge_imports("", ["import java.util.Map;"]).strip() == "import java.util.Map;")

    # F7's generalisation arm: deepseek-coder-v2 answers with a whole test class,
    # several @Test methods and imports included, where qwen answers with a bare
    # method. Every B and C cell died in the splitter, which parses ONE method
    # declaration; A silently varied between a full suite and an empty one. The
    # trunk consumes one AUT per round, so an answer is normalised to that shape.
    from mutap_java.orchestrator import normalize_to_single_method as norm
    one = "@Test\npublic void t() {\n    assertTrue(X.f(1));\n}"
    check("normalize is a NO-OP on an answer that is already one method "
          "(so the qwen runs stay comparable)", norm(one).strip() == one.strip())
    klass = ("import org.junit.Test;\n\npublic class FooTest {\n"
             "    @Test\n    public void a() {\n        assertNull(L.f(null));\n    }\n\n"
             "    @Test\n    public void b() {\n        assertEquals(1, L.g());\n    }\n}")
    merged = norm(klass, "test_round_0")
    check("a whole class collapses to exactly one @Test method", merged.count("@Test") == 1)
    check("no class declaration survives", "class FooTest" not in merged)
    check("every assertion is preserved, not just the first method's",
          "assertNull(L.f(null));" in merged and "assertEquals(1, L.g());" in merged)
    check("braces stay balanced", merged.count("{") == merged.count("}"))
    check("imports are stripped from the method body", "import " not in merged)

    from mutap_java.orchestrator import extract_candidate
    prev = "@Test\npublic void test_x() { assertTrue(A.f()); }"
    # deepseek answered one repair with nothing but import lines. Stripping them
    # left "", which compiled inside the shell and then crashed the splitter on
    # parseMethodDeclaration(""). The previous candidate must survive instead.
    got, imps = extract_candidate("```java\nimport org.junit.Test;\nimport org.junit.Assert;\n```",
                                  "test_x", fallback=prev)
    check("a reply with imports but no method keeps the previous candidate", got == prev)
    check("its imports are still harvested", len(imps) == 2)
    got2, _ = extract_candidate("```java\n@Test\npublic void whatever() { assertFalse(A.g()); }\n```",
                                "test_x", fallback=prev)
    check("a real reply replaces the candidate and is renamed",
          "test_x(" in got2 and "assertFalse(A.g())" in got2)
    got3, _ = extract_candidate("no java here at all", "test_x", fallback=prev)
    check("a reply with no method at all falls back too", got3 == prev)

    # Condition A has no behavior repair, so the unit the D6.3 filter can drop is
    # the whole @Test method. Merging a verbose model's answer made the suite
    # all-or-nothing and left A measurable in 4 of 34 deepseek runs.
    from mutap_java.orchestrator import normalize_to_methods, extract_methods_candidate
    klass = ("public class T {\n    @Test\n    public void a() { assertNull(f()); }\n"
             "    @Test\n    public void b() { assertEquals(1, g()); }\n}")
    sep = normalize_to_methods(klass, "test_condition_a")
    check("condition A keeps the model's methods separate", sep.count("@Test") == 2)
    check("separated methods get unique names",
          "test_condition_a_1" in sep and "test_condition_a_2" in sep)
    check("B and C still merge, since their splitter parses one declaration",
          norm(klass, "test_round_0").count("@Test") == 1)
    check("separation is a no-op on a single-method answer",
          normalize_to_methods(one, "p").strip() == one.strip())
    gotA, _ = extract_methods_candidate("```java\nimport org.junit.Test;\n```", "p", fallback=one)
    check("A falls back too when a reply carries no method", gotA == one)

    rp = repair_prompt("@Test void t(){}", "cannot find symbol: class HashMap")
    check("repair_prompt shows the compiler error", "cannot find symbol" in rp)
    check("repair_prompt explicitly invites imports", "import" in rp)

    for label, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    all_ok = all(ok for _, ok in checks)
    print(f"test_orchestrator: {'PASS' if all_ok else 'FAIL'} ({sum(ok for _, ok in checks)}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
