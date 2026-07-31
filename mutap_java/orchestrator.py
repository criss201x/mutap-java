"""The augmentation loop -- MuTAP's Algorithm 1, the orchestrator the original
project never shipped as runnable code (docs/INFORME_ANALISIS_MuTAP.md §4:
"el bucle del Algoritmo 1 no existe como codigo ejecutable").

This module keeps the *pure* loop logic (pick the next unused surviving mutant,
decide when to stop, fold a round into the running state) separate from the parts
that drive Maven, so the decision logic is host-testable without a container
(compuerta 8a). The Maven-driven pieces (generate/refine an AUT, measure MS) live
in run_loop() and reuse F2's mutation_score and F3's behavior_repair unchanged.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, TYPE_CHECKING

from mutap_java import behavior_repair, maven, mutation_score, prompts, shell, subject

if TYPE_CHECKING:
    from mutap_java.sandbox import Workspace
    from mutap_java.subject import FocalMethodEntry

#: How many compile-repair re-prompts a candidate gets before it is discarded.
#: Shared by A, B and C, so raising it is condition-neutral. Default 2 keeps the
#: F5/F6 runs reproducible; F7 raises it because the screening showed the model
#: burning attempts on a wrong package for a real class (it answered
#: `import java.util.ConcurrentHashMap;`, which does not resolve) -- a mistake it
#: can plausibly correct if given another look at the same error (FASE_7 §3.2).
#: `or "2"` rather than a dict default: docker-compose forwards an unset var
#: as the EMPTY STRING, and int("") raises.
COMPILE_REPAIR_BUDGET = int(os.environ.get("MUTAP_COMPILE_BUDGET") or "2")

SYSTEM_WRITE = "You are a professional who writes Java JUnit 4 test methods."
SYSTEM_REPAIR = "You are a professional who repairs a Java JUnit 4 test method so it compiles."


class StopReason(str, Enum):
    MS_100 = "MS_100"  # every mutant killed (unreachable here: equivalent mutants, §3)
    NO_UNUSED_SURVIVORS = "NO_UNUSED_SURVIVORS"  # Alg. 5 line 8 exhaustion -- the expected stop
    ROUND_BUDGET = "ROUND_BUDGET"  # safety cap R_max
    NOTHING_MEASURABLE = "NOTHING_MEASURABLE"  # no survivors AND no kills: every
    # mutant problematic, so there is nothing to iterate on and nothing to score


@dataclass
class LoopState:
    """Running state across rounds. `killed`/`survived`/`problematic` partition the
    frozen signal set; `used` tracks which survivors have already seeded a prompt."""

    all_mutant_ids: list[str]
    killed: set[str] = field(default_factory=set)
    survived: set[str] = field(default_factory=set)
    problematic: set[str] = field(default_factory=set)
    used: set[str] = field(default_factory=set)

    def set_verdicts(self, killed, survived, problematic) -> None:
        self.killed = set(killed)
        self.survived = set(survived)
        self.problematic = set(problematic)

    def ms(self) -> float | None:
        denom = len(self.killed) + len(self.survived)
        return (len(self.killed) / denom) if denom > 0 else None

    def next_survivor(self) -> str | None:
        """Next surviving mutant not yet used as a prompt seed, in signal-set order
        (deterministic). One mutant per round, used at most once (D4.3)."""
        for mid in self.all_mutant_ids:
            if mid in self.survived and mid not in self.used:
                return mid
        return None


def should_stop(state: LoopState, round_index: int, r_max: int) -> "StopReason | None":
    if not state.survived:
        # An empty survivor set means one of two opposite things. Every mutant
        # killed is MS_100; every mutant PROBLEMATIC is nothing measurable at
        # all, and reporting that as a perfect score is how a degenerate run
        # comes to look like the best one. Observed in F7's generalisation arm,
        # where B stopped with MS_100 on runs whose 17 mutants were all
        # PROBLEMATIC and whose MS was None.
        if state.killed:
            return StopReason.MS_100
        return StopReason.NOTHING_MEASURABLE
    if state.next_survivor() is None:
        return StopReason.NO_UNUSED_SURVIVORS
    if round_index >= r_max:
        return StopReason.ROUND_BUDGET
    return None


def is_monotonic_nondecreasing(ms_series: list) -> bool:
    vals = [m for m in ms_series if m is not None]
    return all(vals[i] <= vals[i + 1] for i in range(len(vals) - 1))


def has_strict_increase(ms_series: list) -> bool:
    vals = [m for m in ms_series if m is not None]
    return any(vals[i] < vals[i + 1] for i in range(len(vals) - 1))


def killed_sets_are_nested(killed_series: list) -> bool:
    """killed(i) must be a superset of killed(i-1): adding @Test methods can only
    keep mutants killed, never revive them (§5.3 monotonicity)."""
    for i in range(1, len(killed_series)):
        if not set(killed_series[i]).issuperset(set(killed_series[i - 1])):
            return False
    return True


@dataclass
class CompileRepairResult:
    test: str | None  # the first compiling version, or None if the budget ran out
    attempts: int  # how many compile attempts were made (1 = compiled first try)
    last_error: str | None  # the compiler error when it never compiled -- persisted
    # for the graceful, visible degradation of D4.4 (a hard-subject symptom shows up
    # here instead of silently lowering MS)


def compile_repair(
    raw_test: str,
    compile_fn: "Callable[[str], tuple[bool, str]]",
    reprompt_fn: "Callable[[str, str], str]",
    budget: int = 2,
) -> CompileRepairResult:
    """The essence of ChatTester's compile loop (D4.4), decoupled from Maven so
    the retry/budget logic is host-testable: `compile_fn(test) -> (ok, error)`
    drives compilation, `reprompt_fn(test, error) -> new_test` asks the model to
    fix the marked error. Returns the first version that compiles, or None with
    the last error once the budget is spent.
    """
    test = raw_test
    for attempt in range(1, budget + 2):  # budget re-prompts => budget+1 compile tries
        ok, error = compile_fn(test)
        if ok:
            return CompileRepairResult(test=test, attempts=attempt, last_error=None)
        if attempt == budget + 1:
            return CompileRepairResult(test=None, attempts=attempt, last_error=error)
        test = reprompt_fn(test, error)
    return CompileRepairResult(test=None, attempts=budget + 1, last_error="unreachable")


# --------------------------------------------------------------------------- #
# Text helpers (pure)                                                          #
# --------------------------------------------------------------------------- #

def extract_method(response: str) -> str:
    """Pull the test method out of an LLM response. Handles a fenced ```...```
    block (real chat models) and a bare method (the FixtureLLM/ScriptedLLM
    doubles return the method directly)."""
    fence = re.search(r"```(?:java)?\s*(.*?)```", response, re.DOTALL)
    body = fence.group(1) if fence else response
    return body.strip()


_IMPORT_RE = re.compile(r"^[ \t]*import\s+(?:static\s+)?[\w.*]+\s*;[ \t]*$", re.M)


def split_imports(source: str) -> "tuple[str, list[str]]":
    """Separate `import` statements from the rest of a returned snippet.

    Needed because compile-repair used to be structurally unable to fix the most
    common compile error there is. The model only ever returned a method body,
    while the shell's import block was fixed by the caller, so "cannot find
    symbol: class HashMap" was unrepairable no matter how many attempts it got --
    F7's screening lost 7 of 14 candidate subjects to exactly that (FASE_7 §3.2).
    Letting the repair reply carry imports closes the loop the same way a
    developer would: read the error, add the import.
    """
    imports = [m.group(0).strip() for m in _IMPORT_RE.finditer(source)]
    body = _IMPORT_RE.sub("", source).strip()
    return unwrap_class(body), imports


def merge_imports(base: str, extra: list) -> str:
    """Combine the subject's own RepoData imports with those accumulated during
    repair, dropping duplicate simple names (Java rejects importing the same one
    twice from different packages) while keeping `base` first, so an explicit
    subject import keeps precedence."""
    out, seen = [], set()
    for line in (base or "").splitlines():
        s = line.strip()
        if s.startswith("import "):
            out.append(s)
            seen.add(s.rstrip(";").split(".")[-1])
    for imp in extra:
        s = imp.strip()
        name = s.rstrip(";").split(".")[-1]
        if s not in out and (name == "*" or name not in seen):
            out.append(s)
            seen.add(name)
    return "\n".join(out)


_CLASS_DECL_RE = re.compile(r"\b(?:public\s+|final\s+|abstract\s+)*class\s+\w+[^{]*\{", re.M)


def unwrap_class(source: str) -> str:
    """Return the members of a class declaration, or `source` unchanged.

    Asking the repair reply for imports made the model escalate from returning a
    method to returning a whole file -- imports plus `public class FooMutapTest
    { ... }`. Stripping the imports then left a class declaration to be injected
    into the shell's //TOFILL, i.e. a class nested inside a class. Prompt wording
    alone is not a guarantee, so the shape is corrected structurally here.
    """
    m = _CLASS_DECL_RE.search(source)
    if not m:
        return source
    depth, start = 1, m.end()
    for i in range(start, len(source)):
        c = source[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return source[start:i].strip()
    return source[start:].strip()  # unbalanced: take what there is, let javac judge


def repair_prompt(candidate: str, error: str) -> str:
    """The compile-repair re-prompt. Explicitly invites imports (see split_imports)
    while ruling out the whole-file answer that invitation otherwise provokes."""
    return (
        f"# Test method\n{candidate}\n\n# Compiler error\n{error}\n\n"
        "# Instruction\nRepair the test method so it compiles. If a type cannot be "
        "found, add the `import` statements it needs before the method. Return the "
        "imports and the single @Test method only, enclosed in ``` ```. Do NOT "
        "include a package statement or a class declaration."
    )


_TEST_METHOD_RE = re.compile(
    r"@Test[^\n]*\s*(?:public\s+|final\s+)*void\s+\w+\s*\([^)]*\)[^{]*\{", re.M)


def _method_bodies(source: str) -> list:
    """Bodies of every @Test method in `source`, by brace matching."""
    out = []
    for m in _TEST_METHOD_RE.finditer(source):
        depth, start = 1, m.end()
        for i in range(start, len(source)):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    out.append(source[start:i].strip())
                    break
    return out


def normalize_to_single_method(source: str, method_name: str = "test_generated") -> str:
    """Reduce a model's answer to the ONE @Test method the trunk consumes.

    The loop's contract, inherited from MuTAP's Algorithm 1, is one AUT per
    round: behavior repair splits that method into per-assertion probes, and the
    splitter parses it with parseMethodDeclaration. Nothing in the harness
    accepts a class.

    qwen2.5-coder happens to answer with a bare method, so this was never
    exercised; deepseek-coder-v2 answers with a whole test class, several @Test
    methods and imports included. F7's generalisation arm lost every B and C cell
    to the splitter refusing to parse that, while A silently varied between a
    full suite and an empty one depending on whether compile-repair had happened
    to fire and unwrap it. Two models were being given two different conditions.

    Merges the bodies rather than keeping the first, so the assertions the model
    produced are preserved and the splitter can judge them one by one. It is a
    NO-OP on an answer that already is a single method, which is what keeps the
    already-collected qwen runs comparable.
    """
    body, _imports = split_imports(source)   # also unwraps a class declaration
    bodies = _method_bodies(body)
    if len(bodies) <= 1:
        return body
    merged = "\n".join(b for b in bodies if b.strip())
    return f"@Test\npublic void {method_name}() {{\n{merged}\n}}"


def normalize_to_methods(source: str, prefix: str) -> str:
    """Keep a model's @Test methods SEPARATE, renamed uniquely.

    For condition A, which has no behavior repair, the unit the D6.3 filter can
    drop is the whole @Test method. Merging a verbose model's answer into one
    method therefore makes the suite all-or-nothing: deepseek-coder-v2 writes six
    to nine methods, and one wrong assertion among their thirty took the entire
    suite out, leaving A measurable in 4 of 34 runs. A run made before the merge
    existed shows the difference directly -- 8 valid methods, 1 invalid, MS=1.0.

    B and C do not have this problem and must NOT use this: their splitter parses
    one method declaration, and behavior repair already works per assertion, so
    merging costs them nothing and the trunk's contract needs it.
    """
    body, _imports = split_imports(source)
    bodies = _method_bodies(body)
    if len(bodies) <= 1:
        return body
    return "\n\n".join(
        f"@Test\npublic void {prefix}_{i}() {{\n{b}\n}}" for i, b in enumerate(bodies, 1))


def extract_methods_candidate(raw: str, prefix: str, fallback: str) -> "tuple[str, list]":
    """`extract_candidate`'s counterpart for condition A: same extraction, import
    harvesting and empty-reply fallback, but methods are kept separate."""
    body, imports = split_imports(extract_method(raw))
    methods = normalize_to_methods(body, prefix)
    if "@Test" not in methods or not methods.strip():
        return fallback, imports
    if methods.count("@Test") == 1:
        methods = rename_test_method(methods, f"{prefix}_1")
    return methods, imports


def extract_candidate(raw: str, method_name: str, fallback: str) -> "tuple[str, list]":
    """A model reply -> (one renamed @Test method, imports it asked for).

    The single place a reply becomes a candidate, so every path -- initial
    generation and every compile-repair re-prompt -- gets the same treatment.
    Splitting that discipline across paths is what let F7's generalisation arm
    fail: generation was normalised while the repair reply was not.

    `fallback` is returned when the reply contains no @Test method at all.
    deepseek-coder-v2 answered one repair with nothing but two import lines;
    stripping those left the empty string, which compiled fine inside the shell
    and then crashed the splitter on parseMethodDeclaration(""). Keeping the
    previous candidate instead lets compile-repair retry or exhaust its budget
    and report honestly, which is the D4.4 degradation, rather than propagating
    something empty into a tool that cannot say why it failed.
    """
    body, imports = split_imports(extract_method(raw))
    method = normalize_to_single_method(body, method_name)
    if "@Test" not in method or not method.strip():
        return fallback, imports
    return rename_test_method(method, method_name), imports


def rename_test_method(method_src: str, new_name: str) -> str:
    """Rename the single test method's identifier so AUTs from different rounds
    never collide in the one suite class (RF4-3). Operates on the `void <name>(`
    signature; a single-method source has exactly one match."""
    return re.sub(r"(\bvoid\s+)(\w+)(\s*\()", rf"\1{new_name}\3", method_src, count=1)


# --------------------------------------------------------------------------- #
# The Maven-driven loop (Algorithm 1)                                          #
# --------------------------------------------------------------------------- #

@dataclass
class LoopResult:
    rounds: list  # one dict per round (rounds.jsonl content)
    stop_reason: str
    final_ms: float | None
    final_suite_src: str
    final_partition: dict  # {killed, survived, problematic} from the full consistency
    # re-measure. NOTE: "partition" here is the verdict partition, unrelated to F7's
    # signal/evaluation split (partition.py) -- the name predates it.
    suite_methods: list = field(default_factory=list)  # the accepted @Test method
    # sources, so the caller can score the suite over a DIFFERENT mutant set than the
    # loop ran on (F7 D7.5: the loop runs on M_signal, the reported score is M_eval)
    imports: str = ""  # subject imports plus any the model added during compile-repair;
    # the caller must render with these or the scored suite will not compile


def run_loop(
    ws: "Workspace",
    entry: "FocalMethodEntry",
    signal_mutants: list,
    mutants_dir: Path,
    llm,
    out_dir: Path,
    subject_name: str,
    r_max: int = 10,
) -> LoopResult:
    focal_path = subject.focal_source_path(ws.root, entry.package_name, entry.class_name)
    suite_class = shell.test_class_name(entry.class_name)  # e.g. StringsMutapTest
    probe_class = entry.class_name + "ProbeTest"
    by_id = {m["id"]: m for m in signal_mutants}

    state = LoopState([m["id"] for m in signal_mutants])
    rounds: list = []
    suite_methods: list = []  # repaired @Test method sources, one per accepted round
    # Imports the model asked for while fixing compile errors. Accumulated across
    # rounds and fed to every place a class is rendered -- the suite, the trial
    # compile, and behavior repair's probe class -- since a method repaired with
    # an import must carry it everywhere it is compiled (the F5 probe-class bug).
    extra_imports: list = []

    def imports() -> str:
        return merge_imports(entry.test_import, extra_imports)

    def write_suite() -> None:
        rendered = shell.render_shell(entry.package_name, suite_class, imports())
        suite_src = shell.inject(rendered, "\n\n".join(suite_methods))
        path = subject.test_source_path(ws.root, entry.package_name, suite_class)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(suite_src, encoding="utf-8")

    def measure(ids_to_measure: list, round_dir: Path) -> dict:
        mutants = [m for m in signal_mutants if m["id"] in ids_to_measure]
        per_mutant = mutation_score.measure(
            ws, mutants_dir, mutants, focal_path, suite_class, round_dir, subject_name
        )
        return per_mutant

    def refine(raw_response: str, round_dir: Path, method_name: str) -> "behavior_repair.RepairResult":
        """compile-repair (D4.4) then behavior repair against the PUT original (D4.2)."""
        method, gen_imports = extract_candidate(raw_response, method_name, fallback="")
        for imp in gen_imports:
            if imp not in extra_imports:
                extra_imports.append(imp)

        def compile_fn(candidate: str) -> tuple:
            trial = list(suite_methods) + [candidate]
            rendered = shell.render_shell(entry.package_name, suite_class, imports())
            path = subject.test_source_path(ws.root, entry.package_name, suite_class)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(shell.inject(rendered, "\n\n".join(trial)), encoding="utf-8")
            ok, log = maven.compile_only(ws.root, round_dir / "compile_repair")
            err = "" if ok else (log.read_text(encoding="utf-8")[-1500:] if log.exists() else "compile failed")
            return ok, err

        def reprompt_fn(candidate: str, error: str) -> str:
            raw = llm.complete(SYSTEM_REPAIR, repair_prompt(candidate, error))
            fixed, imps = extract_candidate(raw, method_name, fallback=candidate)
            for imp in imps:
                if imp not in extra_imports:
                    extra_imports.append(imp)
            return fixed

        cr = compile_repair(method, compile_fn, reprompt_fn, budget=COMPILE_REPAIR_BUDGET)
        ws.reset()  # discard the dirty tree left by compile attempts; focal stays pristine
        if cr.test is None:
            return behavior_repair.RepairResult(iut_src=None, records=[], regenerate=True), cr

        rr = behavior_repair.repair(
            cr.test, ws, entry.package_name, probe_class, round_dir / "repair", subject_name,
            test_import=imports(),
        )
        return rr, cr

    # ---- round 0: initial generation ----
    round0_dir = out_dir / "round_0"
    round0_dir.mkdir(parents=True, exist_ok=True)
    prompt0 = prompts.initial_prompt(entry.package_name, entry.class_name, entry.method_statement, entry.method_body)
    (round0_dir / "prompt.txt").write_text(prompt0, encoding="utf-8")
    resp0 = llm.complete(SYSTEM_WRITE, prompt0)
    (round0_dir / "response.java").write_text(resp0, encoding="utf-8")

    rr0, cr0 = refine(resp0, round0_dir, "test_round_0")
    if rr0.iut_src is None:
        raise RuntimeError("round 0 produced no usable IUT (initial generation failed)")
    suite_methods.append(rr0.iut_src)
    write_suite()
    ws.commit("round 0: IUT")

    per0 = measure([m["id"] for m in signal_mutants], round0_dir / "measure")
    _apply_partition(state, per0)
    rounds.append(_round_record(0, None, None, rr0, state, prev_killed=set()))

    # ---- augmentation rounds ----
    i = 1
    stop_reason = None
    while True:
        stop = should_stop(state, i, r_max)
        if stop is not None:
            stop_reason = stop.value
            break

        sm_id = state.next_survivor()
        state.used.add(sm_id)
        mutant = by_id[sm_id]
        prev_killed = set(state.killed)

        round_dir = out_dir / f"round_{i}"
        round_dir.mkdir(parents=True, exist_ok=True)
        current_suite = "\n\n".join(suite_methods)
        prompt = prompts.augmented_prompt(
            entry.package_name, entry.class_name, entry.method_statement,
            entry.method_body, current_suite, mutant["mutated_method_src"],
        )
        (round_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
        resp = llm.complete(SYSTEM_WRITE, prompt)
        (round_dir / "response.java").write_text(resp, encoding="utf-8")

        rr, cr = refine(resp, round_dir, f"test_round_{i}")

        if rr.iut_src is None:
            # AUT unusable (didn't compile after retries, or every assertion discarded).
            # Graceful degradation (D4.4): log it, keep the mutant used, keep going.
            rec = _round_record(i, sm_id, mutant, rr, state, prev_killed, aut_valid=False,
                                 compile_error=cr.last_error)
            rounds.append(rec)
            i += 1
            continue

        suite_methods.append(rr.iut_src)
        write_suite()
        ws.commit(f"round {i}: +AUT for {sm_id}")

        to_measure = sorted(state.survived | state.problematic)
        peri = measure(to_measure, round_dir / "measure")
        _merge_partition(state, peri)
        rounds.append(_round_record(i, sm_id, mutant, rr, state, prev_killed, aut_valid=True))
        i += 1

    # ---- final full re-measure: validates the incremental monotonicity argument (§5.3) ----
    final_dir = out_dir / "final_measure"
    per_final = measure([m["id"] for m in signal_mutants], final_dir)
    final_partition = {
        "killed": sorted(k for k, v in per_final.items() if v.value == "KILLED"),
        "survived": sorted(k for k, v in per_final.items() if v.value == "SURVIVED"),
        "problematic": sorted(k for k, v in per_final.items() if v.value == "PROBLEMATIC"),
    }

    rendered = shell.render_shell(entry.package_name, suite_class, imports())
    final_suite = shell.inject(rendered, "\n\n".join(suite_methods))
    return LoopResult(rounds, stop_reason, state.ms(), final_suite, final_partition,
                      suite_methods=list(suite_methods), imports=imports())


def _apply_partition(state: LoopState, per_mutant: dict) -> None:
    state.set_verdicts(
        killed=[k for k, v in per_mutant.items() if v.value == "KILLED"],
        survived=[k for k, v in per_mutant.items() if v.value == "SURVIVED"],
        problematic=[k for k, v in per_mutant.items() if v.value == "PROBLEMATIC"],
    )


def _merge_partition(state: LoopState, per_mutant: dict) -> None:
    """Only the not-yet-killed mutants were re-measured; already-killed ones stay
    killed (monotonicity, §5.3). Merge the new verdicts on top of the kept kills."""
    new_killed = {k for k, v in per_mutant.items() if v.value == "KILLED"}
    new_survived = {k for k, v in per_mutant.items() if v.value == "SURVIVED"}
    new_problematic = {k for k, v in per_mutant.items() if v.value == "PROBLEMATIC"}
    state.killed = state.killed | new_killed
    state.survived = new_survived
    state.problematic = new_problematic


def _round_record(round_i, sm_id, mutant, rr, state, prev_killed, aut_valid=True, compile_error=None):
    from collections import Counter

    actions = Counter(r.action.value for r in rr.records) if rr and rr.records else {}
    newly_killed = sorted(set(state.killed) - set(prev_killed))
    return {
        "round": round_i,
        "mutant_used": sm_id,
        "mutant_mutation": mutant["mutated"] if mutant else None,
        "aut_valid": aut_valid,
        "compile_error": compile_error,
        "repairs": dict(actions),
        "newly_killed": newly_killed,
        "killed": sorted(state.killed),
        "survived": sorted(state.survived),
        "problematic": sorted(state.problematic),
        "ms": state.ms(),
    }
