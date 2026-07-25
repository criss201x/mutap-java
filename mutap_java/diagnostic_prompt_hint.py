#!/usr/bin/env python3
"""Diagnostic, NOT part of the verified pipeline: re-attempts the exact m014 and
m027 augmented-round prompts from the real isNumber run (docs/INFORME_EVIDENCIA.md
§5.2), changing ONLY one added generic hint about ordinal character comparison, to
separate "the model can't do this" from "this specific prompt didn't elicit it".

Why this exists: the informe's original claim ("model capability, not mechanism
failure") was stated without testing whether a differently-worded prompt would
succeed -- a real methodological gap (docs/DECISION_MODELO_LLM.md and the prompt
templates in prompts.py carry over 2023-era GPT-3.5/Codex-tuned phrasing, e.g.
fenced-code-block extraction instead of structured output, largely unrecalibrated
for qwen2.5-coder). This script closes that specific gap empirically rather than
leaving it as speculation.

Design: reuses the SAME LLM (make_llm()), the SAME behavior_repair/compile_repair
pipeline, and swaps in the SAME two mutants (m014, m027, regenerated
deterministically and matched by (operator, line, mutated) -- not by id, same
robust lookup as gate_f2.py) that the real run measured against. The accumulated
"current test method" context is hardcoded VERBATIM from the real run's persisted
prompts (identical across all 3 repetitions, see FASE_5_VERIFICACION.md §9.10) so
the only variable that changes is the added hint. Not asserted against a fixed
pass/fail table -- this is diagnostic evidence for the informe, not a gate.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import behavior_repair, maven, mutation, orchestrator, prompts, sandbox, shell, subject
from mutap_java.llm import LoggingLLM, make_llm
from mutap_java.model import Verdict

SUBJECT = "Zappos_zappos-json"
CLASS_NAME = "Strings"
METHOD_NAME = "isNumber"

# Verbatim from the real run's persisted round_2/prompt.txt and round_4/prompt.txt
# (identical across all 3 repetitions -- FASE_5_VERIFICACION.md §9.10).
SUITE_BEFORE_M014 = """@Test
public void test_round_0() {
    assertFalse(Strings.isNumber(null));
    assertFalse(Strings.isNumber(""));
    assertFalse(Strings.isNumber(" "));
    assertFalse(Strings.isNumber("abc"));
    assertFalse(Strings.isNumber("-abc"));
    assertFalse(Strings.isNumber("123.45.67"));
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("-123"));
    assertTrue(Strings.isNumber("123.45"));
    assertTrue(Strings.isNumber("-123.45"));
}


@Test
public void test_round_1() {
    assertTrue(Strings.isNumber("0"));
}"""

SUITE_BEFORE_M027 = SUITE_BEFORE_M014 + """


@Test
public void test_round_2() {
    assertTrue(Strings.isNumber("-"));
    assertFalse(Strings.isNumber("--123"));
    assertFalse(Strings.isNumber("123-"));
}


@Test
public void test_round_3() {
    assertTrue(Strings.isNumber("123."));
}"""

HINT = (
    "\n\nHint: in Java, characters are compared by their numeric (Unicode/ASCII) "
    "code point. If the mutated snippet changed a comparison operator on a "
    "character (==, !=, <, <=, >, >=), the discriminating input usually needs a "
    "character whose ordinal relationship to the compared literal differs from "
    "every character already used in the current test method above -- not just a "
    "different arrangement of the same characters. Consider trying a character "
    "class not yet exercised (e.g. a letter, or punctuation other than what's "
    "already used)."
)

TARGETS = [
    {"name": "m014", "operator": "ROR", "line": 113, "mutated": "s.charAt(0) < '-'", "suite_before": SUITE_BEFORE_M014},
    {"name": "m027", "operator": "ROR", "line": 119, "mutated": "c >= '.'", "suite_before": SUITE_BEFORE_M027},
]


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "diagnostic-prompt-hint" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def find_target(manifest: list, operator: str, line: int, mutated: str) -> dict | None:
    for m in manifest:
        if m["operator"] == operator and m["line"] == line and m["mutated"] == mutated:
            return m
    return None


def main() -> int:
    out_dir = _new_run_dir()
    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    llm = LoggingLLM(make_llm(), out_dir / "llm_calls.jsonl")

    print(f"== Diagnostic: enriched-prompt retest for m014/m027 ({SUBJECT}) ==")
    print(f"   out: {out_dir}")

    results = []

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)
        suite_class = shell.test_class_name(CLASS_NAME)
        probe_class = CLASS_NAME + "ProbeTest"

        mutants_dir = out_dir / "mutants"
        manifest = mutation.run_mutator(focal_path, entry.method_statement, mutants_dir)
        ws.reset()  # run_mutator doesn't touch the focal file; reset is just hygiene

        for target in TARGETS:
            name = target["name"]
            print(f"\n-- target {name}: {target['operator']} L{target['line']} -> {target['mutated']!r} --")
            m = find_target(manifest, target["operator"], target["line"], target["mutated"])
            if m is None:
                print(f"   FAIL: mutant not found in regenerated manifest (mutator determinism broke?)")
                results.append({"target": name, "outcome": "mutant_not_found"})
                continue

            target_dir = out_dir / name
            target_dir.mkdir(parents=True, exist_ok=True)

            enriched_prompt = (
                prompts.augmented_prompt(
                    entry.package_name, CLASS_NAME, entry.method_statement, entry.method_body,
                    target["suite_before"], m["mutated_method_src"],
                )
                + HINT
            )
            (target_dir / "prompt.txt").write_text(enriched_prompt, encoding="utf-8")

            response = llm.complete(orchestrator.SYSTEM_WRITE, enriched_prompt)
            method = orchestrator.rename_test_method(
                orchestrator.extract_method(response), f"test_diag_{name}"
            )

            def _compile(methods: list) -> tuple:
                rendered = shell.render_shell(entry.package_name, suite_class, entry.test_import)
                path = subject.test_source_path(ws.root, entry.package_name, suite_class)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(shell.inject(rendered, "\n\n".join(methods)), encoding="utf-8")
                ok, log = maven.compile_only(ws.root, target_dir / "compile_repair")
                err = "" if ok else (log.read_text(encoding="utf-8")[-1500:] if log.exists() else "compile failed")
                return ok, err

            def reprompt_fn(candidate: str, error: str) -> str:
                fix_prompt = (
                    f"# Test method\n{candidate}\n\n# Compiler error\n{error}\n\n"
                    "# Instruction\nRepair the test method so it compiles. Return only the "
                    "test method, enclosed in ``` ```."
                )
                return orchestrator.rename_test_method(
                    orchestrator.extract_method(llm.complete(orchestrator.SYSTEM_REPAIR, fix_prompt)),
                    f"test_diag_{name}",
                )

            cr = orchestrator.compile_repair(
                method,
                compile_fn=lambda cand: _compile([target["suite_before"], cand]),
                reprompt_fn=reprompt_fn,
                budget=2,
            )
            ws.reset()

            if cr.test is None:
                print(f"   compile failed after retries: {cr.last_error}")
                results.append({"target": name, "outcome": "compile_failed", "raw_response": response})
                continue

            rr = behavior_repair.repair(
                cr.test, ws, entry.package_name, probe_class, target_dir / "repair", SUBJECT,
                test_import=entry.test_import,
            )
            if rr.iut_src is None:
                print("   behavior repair discarded every assertion (regenerate=True)")
                results.append({"target": name, "outcome": "no_usable_iut", "raw_response": response})
                continue

            (target_dir / "IUT.java").write_text(rr.iut_src, encoding="utf-8")

            # target["suite_before"] is already valid, complete Java (multiple
            # concatenated @Test methods); no need to split and rejoin it, just
            # append the new method -- exact whitespace between methods has no
            # semantic effect on compilation or test execution.
            full_suite = target["suite_before"] + "\n\n\n" + rr.iut_src
            rendered = shell.render_shell(entry.package_name, suite_class, entry.test_import)
            path = subject.test_source_path(ws.root, entry.package_name, suite_class)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(shell.inject(rendered, full_suite), encoding="utf-8")
            ws.commit(f"diagnostic suite for {name}")

            mutant_path = mutants_dir / m["file"]
            focal_path.write_bytes(mutant_path.read_bytes())
            measure_result = maven.compile_and_test(ws.root, suite_class, target_dir / "measure", SUBJECT)
            ws.reset()

            killed = measure_result.compiled and any(
                tc.verdict == Verdict.ASSERT_FAIL for tc in measure_result.testcases
            )
            print(f"   new method: {method[:200]}")
            print(f"   RESULT: {'KILLED' if killed else 'still SURVIVED'} with the enriched prompt")
            results.append({
                "target": name, "outcome": "killed" if killed else "survived",
                "raw_response": response, "final_method": rr.iut_src,
            })

    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n== Diagnostic done -> {out_dir} ==")
    for r in results:
        print(f"  {r['target']}: {r['outcome']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
