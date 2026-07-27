#!/usr/bin/env python3
"""Condition C of the F6 ablation: the proposal.

Same trunk as B -- same zero-shot generator, same compile-repair, same behavior
repair against the pristine PUT -- but the strengthening signal is a critic agent
that reasons about the method's implicit specification (postconditions, edge
cases, discriminative strength of the assertions). It never sees a mutant and
never receives the signal set.

The isolation barrier is architectural, not a matter of prompt discipline: see
critic_agent.py's module docstring and FASE_6_ABLACION_ABC.md §3.1. Measurement
over the signal set happens here, AFTER the loop is finished, so C is scored on
mutants it never saw -- that is the anti-circularity guarantee.

Subject via environment (same as run_experiment.py):
  MUTAP_SUBJECT / MUTAP_CLASS / MUTAP_METHOD
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mutap_java import critic_agent, critic_loop, measure_suite, sandbox, subject
from mutap_java.llm import LoggingLLM, make_llm

SUBJECT = os.environ.get("MUTAP_SUBJECT", "Zappos_zappos-json")
CLASS_NAME = os.environ.get("MUTAP_CLASS", "Strings")
METHOD_NAME = os.environ.get("MUTAP_METHOD", "isNumber")


def repodata_path() -> Path:
    root = Path(os.environ.get("MUTAP_REPODATA_ROOT", "/opt/thirdparty/ChatTester/RepoData"))
    return root / f"{SUBJECT}.json"


def out_root() -> Path:
    return Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))


def _new_run_dir() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = out_root() / "c-real" / f"{CLASS_NAME}_{METHOD_NAME}" / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    out_dir = _new_run_dir()
    entry = subject.load_entry(repodata_path(), CLASS_NAME, METHOD_NAME)
    focal_fqn = f"{entry.package_name}.{CLASS_NAME}"

    provider = os.environ.get("LLM_PROVIDER", "fixture")
    model = os.environ.get("LLM_MODEL", "")
    if provider == "fixture":
        print(
            "WARNING: LLM_PROVIDER=fixture does not support structured output; the "
            "critic needs a provider implementing complete_structured (LLM_PROVIDER=local)."
        )
    llm = LoggingLLM(make_llm(), out_dir / "llm_calls.jsonl")

    print(f"== Condition C (semantic critic): {SUBJECT} :: {focal_fqn}.{entry.method_statement} ==")
    print(f"   provider={provider} model={model!r}")
    print(f"   critic prompt {critic_agent.PROMPT_VERSION} sha256={critic_agent.prompt_sha256()[:16]}...")
    print(f"   out: {out_dir}")

    with sandbox.open_subject(SUBJECT) as ws:
        focal_path = subject.focal_source_path(ws.root, entry.package_name, CLASS_NAME)

        print("-- generating + freezing the signal set (measuring instrument only) --")
        signal_set = measure_suite.build_frozen_signal_set(
            ws, entry, focal_path, SUBJECT, focal_fqn, out_dir
        )
        print(f"   {len(signal_set['mutants'])} mutants in the signal set (the critic never sees them)")

        print("-- running the critic loop (calls the real model; can take a while) --")
        result = critic_loop.run_critic_loop(ws, entry, llm, out_dir, SUBJECT, r_max=10)
        print(f"   stopped: {result.stop_reason} after {len(result.rounds)} rounds")

        print("-- post-hoc measurement over the frozen signal set --")
        measurement = measure_suite.measure_final_suite(
            ws, entry, result.suite_methods, signal_set["mutants"], out_dir / "mutants",
            out_dir, SUBJECT, filter_invalid=False,
        )

    with open(out_dir / "rounds.jsonl", "w", encoding="utf-8") as f:
        for r in result.rounds:
            f.write(json.dumps(r) + "\n")
    (out_dir / "final_suite.java").write_text(result.final_suite_src, encoding="utf-8")
    (out_dir / "measurement.json").write_text(json.dumps(measurement.to_json(), indent=2), encoding="utf-8")
    (out_dir / "loop_result.json").write_text(
        json.dumps(
            {
                "stop_reason": result.stop_reason,
                "n_rounds": len(result.rounds),
                "n_proposed_total": result.n_proposed_total,
                "n_accepted_total": result.n_accepted_total,
                "n_duplicate_total": result.n_duplicate_total,
                "intervention_rate": result.intervention_rate,
                "ms": measurement.ms,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    critic_loop.write_audit(result, out_dir / "critic_audit.md")

    meta = {
        "condition": "C", "subject": SUBJECT, "class": CLASS_NAME, "method": METHOD_NAME,
        "llm_provider": provider, "llm_model": model,
        "critic_prompt_version": critic_agent.PROMPT_VERSION,
        "critic_prompt_sha256": critic_agent.prompt_sha256(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.environ.get("HOSTNAME", "?"),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    v = measurement.validity
    print("\n== Done (condition C) ==")
    print(f"   stop reason        = {result.stop_reason}")
    print(f"   rounds             = {len(result.rounds)}")
    print(f"   proposed/accepted  = {result.n_proposed_total}/{result.n_accepted_total} "
          f"(intervention rate: {result.intervention_rate})")
    print(f"   duplicates dropped = {result.n_duplicate_total} (re-proposals of assertions "
          f"already in the suite)")
    print(f"   regression check   = {len(v.invalid_methods)}/{v.n_total} violations "
          f"(expected 0: behavior repair guarantees it)")
    print(f"   MS                 = {measurement.ms}")
    print(f"   audit for manual inspection -> {out_dir / 'critic_audit.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
