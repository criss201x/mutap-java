"""Condition C's loop: the same shape as B's `orchestrator.run_loop`, changing
ONLY the source of the strengthening signal.

    B:  take an unused surviving mutant -> inject it into the prompt -> the model
        writes a test -> compile-repair -> behavior repair vs the pristine PUT ->
        append to the suite -> re-measure the signal set
    C:  ask the critic about (focal method, current assertions) -> proposed
        assertions -> compile-repair -> behavior repair vs the pristine PUT ->
        append to the suite -> (no measurement: C never sees MS)

Everything outside the signal is deliberately the SAME code as B, not a
reimplementation: `orchestrator.compile_repair`, `orchestrator.extract_method`,
`orchestrator.rename_test_method`, `behavior_repair.repair`, `shell`, `subject`,
`maven.compile_only`. The two conditions therefore differ in one variable, and
the trunk's guarantees (in particular the regression-oracle invariant) hold
identically in both.

This module does NOT import `mutation` or `mutation_score`: measurement over the
signal set is a separate, post-hoc step (`measure_suite.py`), which is what makes
C's evaluation non-circular by construction -- it is scored on mutants it never
saw. See FASE_6_ABLACION_ABC.md §3.4 and §4.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

from mutap_java import behavior_repair, critic_agent, maven, orchestrator, prompts, shell, subject
from mutap_java.model import RepairAction

if TYPE_CHECKING:
    from mutap_java.sandbox import Workspace
    from mutap_java.subject import FocalMethodEntry


class CriticStopReason(str, Enum):
    """Explicit analogues of B's StopReason, so the iteration budget is
    comparable between conditions rather than incidentally different."""

    NO_PROPOSALS = "CRITIC_NO_PROPOSALS"  # analogue of NO_UNUSED_SURVIVORS: signal exhausted
    ONLY_DUPLICATES = "CRITIC_ONLY_DUPLICATES"  # the precise analogue of B's
    # no-reuse rule (D4.3: a mutant seeds at most one round, tracked in `used`).
    # Without it C re-proposes assertions already in the suite and burns its round
    # budget on them, which makes the budget incomparable between conditions --
    # observed in the first pilot, where rounds 4-9 repeated round 3 verbatim.
    FIXPOINT = "CRITIC_FIXPOINT"  # proposed, but nothing survived the trunk -- at
    # temperature=0 with an unchanged suite the next call would be identical, so
    # iterating would only repeat (determinism verified 3/3 in B)
    REDUNDANT_AFTER_REPAIR = "CRITIC_REDUNDANT_AFTER_REPAIR"  # everything survived
    # the trunk, but behavior repair transformed it into text already present in
    # the suite (observed: a proposal FLIPped into byte-identical text to an
    # earlier round's KEPT assertion). The pre-repair no-reuse check cannot catch
    # this -- it only sees what was PROPOSED, not what a FLIP/REWRITE will produce
    # -- so it is caught here, after refine(), instead of appending a duplicate
    # @Test method.
    ROUND_BUDGET = "ROUND_BUDGET"  # same safety cap as B
    PARSE_ERROR = "CRITIC_PARSE_ERROR"  # malformed critic output: visible degradation
    # (the D4.4 pattern), never silently treated as "no proposals"


@dataclass
class CriticLoopResult:
    rounds: list = field(default_factory=list)
    stop_reason: str = ""
    final_suite_src: str = ""
    suite_methods: list = field(default_factory=list)
    n_proposed_total: int = 0
    n_accepted_total: int = 0
    n_duplicate_total: int = 0  # proposals dropped as already present in the suite
    imports: str = ""  # subject imports plus any added during compile-repair

    @property
    def intervention_rate(self) -> "float | None":
        """Accepted / proposed over the whole run. The anti-circularity
        diagnostic of FASE_6_ABLACION_ABC.md §5.3: ~0 means C collapsed to A.

        Duplicates are excluded from the numerator by construction (they are
        never accepted) but counted in the denominator, so a critic that mostly
        repeats itself shows a LOW rate rather than a misleading 1.0."""
        if self.n_proposed_total == 0:
            return None
        return self.n_accepted_total / self.n_proposed_total


def normalize_assertion(assertion: str) -> str:
    """Key for the no-reuse rule. Deliberately conservative: only leading and
    trailing whitespace and a trailing semicolon are stripped. Internal
    whitespace is NEVER collapsed, because it can be significant inside a string
    literal -- `isNumber("123 ")` and `isNumber("123")` are different tests, and
    treating them as the same proposal would silently discard a real one."""
    return assertion.strip().rstrip(";").strip()


def current_assertions_text(suite_methods: list) -> str:
    """What the critic is shown as "the current assertions": the test methods
    themselves, exactly as they stand in the suite file. This is suite state, the
    same thing a human reviewer opening the file would read -- not provenance."""
    return "\n\n".join(suite_methods)


def run_critic_loop(
    ws: "Workspace",
    entry: "FocalMethodEntry",
    llm,
    out_dir: Path,
    subject_name: str,
    r_max: int = 10,
) -> CriticLoopResult:
    suite_class = shell.test_class_name(entry.class_name)
    probe_class = entry.class_name + "ProbeTest"

    rounds: list = []
    suite_methods: list = []
    extra_imports: list = []  # see orchestrator.split_imports
    n_proposed_total = 0
    n_accepted_total = 0
    n_duplicate_total = 0
    seen_assertions: set = set()  # the no-reuse ledger (analogue of B's `used`)
    critic_log = out_dir / "critic_calls.jsonl"
    critic_log.parent.mkdir(parents=True, exist_ok=True)

    def imports() -> str:
        return orchestrator.merge_imports(entry.test_import, extra_imports)

    def write_suite(methods: list) -> None:
        rendered = shell.render_shell(entry.package_name, suite_class, imports())
        path = subject.test_source_path(ws.root, entry.package_name, suite_class)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(shell.inject(rendered, "\n\n".join(methods)), encoding="utf-8")

    def refine(candidate_method: str, round_dir: Path, method_name: str):
        """The trunk, verbatim from B: compile-repair (syntactic, D6.2) then
        behavior repair against the PRISTINE PUT (semantic, D4.2)."""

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
            raw = llm.complete(orchestrator.SYSTEM_REPAIR,
                               orchestrator.repair_prompt(candidate, error))
            body, imps = orchestrator.split_imports(orchestrator.extract_method(raw))
            for imp in imps:
                if imp not in extra_imports:
                    extra_imports.append(imp)
            return orchestrator.rename_test_method(body, method_name)

        cr = orchestrator.compile_repair(candidate_method, compile_fn, reprompt_fn, budget=orchestrator.COMPILE_REPAIR_BUDGET)
        ws.reset()
        if cr.test is None:
            return behavior_repair.RepairResult(iut_src=None, records=[], regenerate=True), cr

        rr = behavior_repair.repair(
            cr.test, ws, entry.package_name, probe_class, round_dir / "repair", subject_name,
            test_import=imports(),
        )
        return rr, cr

    # ---- round 0: identical generation to A and B (shared trunk) ----
    round0_dir = out_dir / "round_0"
    round0_dir.mkdir(parents=True, exist_ok=True)
    prompt0 = prompts.initial_prompt(
        entry.package_name, entry.class_name, entry.method_statement, entry.method_body
    )
    (round0_dir / "prompt.txt").write_text(prompt0, encoding="utf-8")
    resp0 = llm.complete(orchestrator.SYSTEM_WRITE, prompt0)
    (round0_dir / "response.java").write_text(resp0, encoding="utf-8")

    method0 = orchestrator.rename_test_method(
        orchestrator.normalize_to_single_method(
            orchestrator.extract_method(resp0), "test_round_0"), "test_round_0")
    rr0, _ = refine(method0, round0_dir, "test_round_0")
    if rr0.iut_src is None:
        raise RuntimeError("round 0 produced no usable IUT (initial generation failed)")
    suite_methods.append(rr0.iut_src)
    write_suite(suite_methods)
    ws.commit("round 0: IUT")
    # Seed the no-reuse ledger with what the initial generation already asserts,
    # so the critic's first round cannot "contribute" something already there.
    for rec in rr0.records:
        if rec.assertion_final:
            seen_assertions.add(normalize_assertion(rec.assertion_final))
    rounds.append(
        {
            "round": 0,
            "source": "initial_generation",
            "n_proposed": None,
            "n_accepted": 1,
            "repairs": [r.to_json() for r in rr0.records],
        }
    )

    # ---- critic rounds ----
    i = 1
    stop_reason = CriticStopReason.ROUND_BUDGET
    while True:
        if i >= r_max:
            stop_reason = CriticStopReason.ROUND_BUDGET
            break

        round_dir = out_dir / f"round_{i}"
        round_dir.mkdir(parents=True, exist_ok=True)

        context = critic_agent.build_critic_context(
            focal_method_source=entry.method_body,
            focal_method_signature=entry.method_statement,
            current_assertions=current_assertions_text(suite_methods),
        )
        (round_dir / "critic_prompt.txt").write_text(context, encoding="utf-8")

        raw = llm.complete_structured(
            critic_agent.SYSTEM_CRITIC, context, critic_agent.ASSESSMENT_SCHEMA
        )
        (round_dir / "critic_response.json").write_text(raw, encoding="utf-8")

        try:
            assessment = critic_agent.parse_assessment(raw)
        except ValueError as e:
            rounds.append({"round": i, "source": "critic", "error": str(e), "n_proposed": 0, "n_accepted": 0})
            _append_critic_log(critic_log, i, raw, None, 0, 0, error=str(e))
            stop_reason = CriticStopReason.PARSE_ERROR
            break

        n_proposed = len(assessment.proposals)
        n_proposed_total += n_proposed

        if assessment.is_empty:
            _append_critic_log(critic_log, i, raw, assessment, 0, 0)
            rounds.append(
                {"round": i, "source": "critic", "n_proposed": 0, "n_accepted": 0,
                 "rejected": assessment.rejected}
            )
            stop_reason = CriticStopReason.NO_PROPOSALS
            break

        # No-reuse rule, the analogue of B's D4.3: a proposal already present in
        # the suite carries no new signal, so it is dropped rather than appended
        # again. Without this the loop spends its whole budget re-adding the same
        # assertion (observed in the first pilot) and the round count stops being
        # comparable with B's.
        fresh = [p for p in assessment.proposals
                 if normalize_assertion(p.assertion) not in seen_assertions]
        duplicates = [p for p in assessment.proposals
                      if normalize_assertion(p.assertion) in seen_assertions]
        n_duplicate_total += len(duplicates)

        if not fresh:
            _append_critic_log(critic_log, i, raw, assessment, n_proposed, 0,
                               n_duplicates=len(duplicates))
            rounds.append(
                {"round": i, "source": "critic", "n_proposed": n_proposed, "n_accepted": 0,
                 "n_duplicates": len(duplicates),
                 "dimensions": [p.dimension for p in assessment.proposals],
                 "issues": [p.issue for p in assessment.proposals],
                 "proposals": [p.to_json() for p in assessment.proposals],
                 "rejected": assessment.rejected}
            )
            stop_reason = CriticStopReason.ONLY_DUPLICATES
            break

        method_name = f"test_critic_round_{i}"
        candidate = critic_agent.wrap_as_test_method(fresh, method_name)
        (round_dir / "candidate.java").write_text(candidate, encoding="utf-8")

        rr, cr = refine(candidate, round_dir, method_name)

        if rr.iut_src is None:
            # Proposed, but nothing survived compile-repair + behavior repair.
            # The suite is unchanged, so at temperature=0 the next critic call
            # would receive an identical prompt and answer identically.
            _append_critic_log(critic_log, i, raw, assessment, n_proposed, 0,
                               error=cr.last_error)
            rounds.append(
                {"round": i, "source": "critic", "n_proposed": n_proposed, "n_accepted": 0,
                 "n_duplicates": len(duplicates),
                 "dimensions": [p.dimension for p in assessment.proposals],
                 "issues": [p.issue for p in assessment.proposals],
                 "proposals": [p.to_json() for p in assessment.proposals],
                 "compile_error": cr.last_error, "repairs": [r.to_json() for r in rr.records],
                 "rejected": assessment.rejected}
            )
            stop_reason = CriticStopReason.FIXPOINT
            break

        # A proposal can be textually novel yet still contribute nothing: behavior
        # repair may FLIP or REWRITE it into text that collides with something
        # already accepted in an earlier round (only discoverable now, after the
        # trunk has run -- the pre-repair check above only sees the PROPOSED
        # text). If every surviving assertion is already in the suite, this
        # round's method is a pure duplicate and must not be appended.
        final_texts = [normalize_assertion(rec.assertion_final)
                       for rec in rr.records if rec.assertion_final]
        if final_texts and all(t in seen_assertions for t in final_texts):
            for p in assessment.proposals:
                seen_assertions.add(normalize_assertion(p.assertion))
            _append_critic_log(critic_log, i, raw, assessment, n_proposed, 0,
                               n_duplicates=len(duplicates))
            rounds.append(
                {"round": i, "source": "critic", "n_proposed": n_proposed, "n_accepted": 0,
                 "n_duplicates": len(duplicates), "post_repair_duplicate": True,
                 "dimensions": [p.dimension for p in assessment.proposals],
                 "issues": [p.issue for p in assessment.proposals],
                 "proposals": [p.to_json() for p in assessment.proposals],
                 "repairs": [r.to_json() for r in rr.records],
                 "rejected": assessment.rejected}
            )
            stop_reason = CriticStopReason.REDUNDANT_AFTER_REPAIR
            break

        # Accepted = survived behavior repair. Counted from the repair ACTION, not
        # from `assertion_final` (a best-effort annotation that can be None even
        # for a kept assertion). Empty records means the splitter found no
        # assertion to judge, in which case the method passed through whole.
        if rr.records:
            n_accepted = sum(1 for r in rr.records if r.action != RepairAction.DISCARD)
        else:
            n_accepted = len(fresh)
        n_accepted_total += n_accepted

        # Every proposal the critic made this round is now "used", whether or not
        # behavior repair kept it: re-proposing something the trunk already
        # judged carries no new signal either.
        for p in assessment.proposals:
            seen_assertions.add(normalize_assertion(p.assertion))
        # The repaired forms (a FLIPped assertion is textually different from
        # what was proposed) also count as present in the suite.
        for rec in rr.records:
            if rec.assertion_final:
                seen_assertions.add(normalize_assertion(rec.assertion_final))

        # D6.5 append-only: never edit or delete an existing @Test method.
        suite_methods.append(rr.iut_src)
        write_suite(suite_methods)
        ws.commit(f"round {i}: +critic AUT")

        _append_critic_log(critic_log, i, raw, assessment, n_proposed, n_accepted,
                           n_duplicates=len(duplicates))
        rounds.append(
            {"round": i, "source": "critic", "n_proposed": n_proposed, "n_accepted": n_accepted,
             "n_duplicates": len(duplicates),
             "dimensions": [p.dimension for p in assessment.proposals],
             "issues": [p.issue for p in assessment.proposals],
             "proposals": [p.to_json() for p in assessment.proposals],
             "repairs": [r.to_json() for r in rr.records],
             "rejected": assessment.rejected}
        )
        i += 1

    rendered = shell.render_shell(entry.package_name, suite_class, imports())
    final_suite = shell.inject(rendered, "\n\n".join(suite_methods))
    return CriticLoopResult(
        rounds=rounds,
        stop_reason=stop_reason.value,
        final_suite_src=final_suite,
        suite_methods=suite_methods,
        n_proposed_total=n_proposed_total,
        n_accepted_total=n_accepted_total,
        n_duplicate_total=n_duplicate_total,
        imports=imports(),
    )


def _append_critic_log(path: Path, round_i, raw, assessment, n_proposed, n_accepted,
                       error=None, n_duplicates=0) -> None:
    record = {
        "round": round_i,
        "raw_response": raw,
        "n_proposals": n_proposed,
        "n_accepted": n_accepted,
        "n_duplicates": n_duplicates,
        "dimensions": [p.dimension for p in assessment.proposals] if assessment else [],
        "error": error,
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def write_audit(result: CriticLoopResult, path: Path) -> None:
    """The document the researcher reads for the construct-validity inspection
    (FASE_6_ABLACION_ABC.md §5): one entry per intervention, with the dimension,
    the critic's own words, the proposed assertion, and what the trunk did with
    it. Generated automatically so the inspection is over the full record rather
    than over whatever happened to be pasted into a report.
    """
    lines = [
        "# Critic audit trail",
        "",
        "Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify",
        "each `issue` below as **S** (semantic: purpose, postconditions, domain",
        "boundaries, assertion triviality), **V** (leaked execution values), or **M**",
        "(mutant-shaped reasoning). Criterion: 100% S.",
        "",
        f"- stop reason: `{result.stop_reason}`",
        f"- proposals: {result.n_proposed_total} proposed, {result.n_accepted_total} accepted, "
        f"{result.n_duplicate_total} dropped as already present",
        f"- intervention rate: {result.intervention_rate}",
        "",
    ]
    for rec in result.rounds:
        if rec.get("source") != "critic":
            continue
        lines.append(f"## Round {rec['round']}")
        lines.append("")
        proposals = rec.get("proposals") or []
        if not proposals:
            lines.append(f"_No proposals._ (n_proposed={rec.get('n_proposed')})")
            if rec.get("error"):
                lines.append(f"Error: `{rec['error']}`")
            lines.append("")
            continue
        for p in proposals:
            lines.append(f"- **dimension:** `{p['dimension']}`")
            lines.append(f"  - **issue:** {p['issue']}")
            lines.append(f"  - **assertion:** `{p['assertion']}`")
        # Entries the parser could not turn into an assertion are still things the
        # critic said, so the S/V/M inspection must see them too.
        for r in rec.get("rejected") or []:
            raw = r.get("raw") if isinstance(r, dict) else r
            issue = raw.get("issue", "") if isinstance(raw, dict) else ""
            text = raw.get("new_or_revised_assertion", str(raw)) if isinstance(raw, dict) else str(raw)
            lines.append(f"- **dimension:** `{(raw or {}).get('dimension', '?') if isinstance(raw, dict) else '?'}` "
                         f"_(rejected: {r.get('reason') if isinstance(r, dict) else 'unusable'})_")
            if issue:
                lines.append(f"  - **issue:** {issue}")
            lines.append(f"  - **assertion:** `{text.strip()[:200]}`")
        repairs = rec.get("repairs") or []
        if repairs:
            lines.append("")
            lines.append("  Trunk outcome (behavior repair):")
            for r in repairs:
                lines.append(
                    f"  - `{r['assertion_original']}` -> **{r['action']}**"
                    + (f" (new value: `{r['new_value']}`)" if r.get("new_value") is not None else "")
                )
        if rec.get("compile_error"):
            lines.append("")
            lines.append("  Trunk outcome: never compiled within the repair budget.")
        if rec.get("post_repair_duplicate"):
            lines.append("")
            lines.append("  Trunk outcome: survived compile-repair and behavior repair, but the "
                         "repaired text is byte-identical to an assertion already accepted in an "
                         "earlier round (e.g. a FLIP corrected a wrong guess into something already "
                         "present) -- dropped rather than appended as a duplicate @Test method.")
        if rec.get("n_duplicates"):
            lines.append("")
            lines.append(f"  {rec['n_duplicates']} of these were already in the suite and were dropped "
                         f"(no-reuse rule).")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
