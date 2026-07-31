#!/usr/bin/env python3
"""F7's main grid: every frozen subject x {A, B, C} x repetitions.

Resumable by design, because the grid is a dozen hours of unattended compute and
a single subject that misbehaves must not cost the batch. Every cell records its
outcome in a ledger; a re-run skips whatever already succeeded, so the job can be
stopped, inspected and restarted without losing work or silently redoing it.

The partition is active throughout (F7 D7.4/D7.5): B is seeded only from
M_signal and all three conditions are scored only on the reserved M_eval. The
seed is fixed for the whole grid and recorded in the ledger, so every subject's
split is reproducible from it.

Subjects come from the frozen `subjects_f7.json`, never from a fresh screen: the
set is part of the experimental design and re-deriving it mid-experiment would
make the runs incomparable.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
SUBJECTS = Path(os.environ.get("MUTAP_SUBJECTS_FILE", str(HERE / "subjects_f7.json")))
OUT_ROOT = Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))
#: One ledger per model: the second model's cells are a separate experiment and
#: must not resume, or be counted as, the first's.
MODEL = os.environ.get("LLM_MODEL") or "qwen2.5-coder:14b"
LEDGER = OUT_ROOT / (
    "f7_grid_ledger.json" if MODEL == "qwen2.5-coder:14b"
    else f"f7_grid_ledger_{MODEL.replace(':', '_')}.json")

#: `or` rather than a dict default: docker-compose forwards an unset variable
#: as the EMPTY STRING, so .get(k, default) yields "" and never the default.
#: An empty seed silently disables the partition -- the very thing F7 exists
#: to fix -- so the whole grid would have run under the old, biased design.
PARTITION_SEED = os.environ.get("MUTAP_PARTITION_SEED") or "20260728"
REPETITIONS = int(os.environ.get("F7_REPETITIONS") or "3")
#: Condition -> the module that runs it. B is run_experiment (the F4 loop).
CONDITIONS = {
    "A": "mutap_java.run_a",
    "B": "mutap_java.run_experiment",
    "C": "mutap_java.run_c",
}
ONLY = [c for c in (os.environ.get("F7_CONDITIONS") or "A,B,C").split(",") if c.strip()]
#: Restrict to named subjects, as "Class.method" separated by commas. Used for
#: the generalisation arm (D7.7), which runs a subset chosen to span the
#: difficulty range rather than the whole set, to test whether the main grid's
#: result holds for another model without doubling its cost.
SUBSET = {x.strip() for x in (os.environ.get("F7_SUBJECTS") or "").split(",") if x.strip()}


def load_ledger() -> dict:
    if LEDGER.exists():
        try:
            return json.loads(LEDGER.read_text(encoding="utf-8"))
        except Exception:
            pass  # a truncated ledger must not block a restart
    return {"partition_seed": PARTITION_SEED, "cells": {}}


def save_ledger(ledger: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    tmp.replace(LEDGER)  # atomic: a crash mid-write must not corrupt the ledger


def cell_key(subj: dict, cond: str, rep: int) -> str:
    return f"{subj['subject']}::{subj['class']}.{subj['method']}::{cond}::{rep}"


def run_cell(subj: dict, cond: str, rep: int) -> dict:
    env = dict(os.environ)
    env.update({
        "MUTAP_SUBJECT_SOURCE": "d4j",
        "MUTAP_THIRDPARTY_ROOT": os.environ.get(
            "MUTAP_THIRDPARTY_ROOT", "/opt/mutap/out/d4j_subjects"),
        "MUTAP_SUBJECT": subj["subject"],
        "MUTAP_CLASS": subj["class"],
        "MUTAP_METHOD": subj["method"],
        "MUTAP_PACKAGE": subj["package"],
        "MUTAP_STATEMENT": subj["statement"],
        "MUTAP_PARTITION_SEED": PARTITION_SEED,
    })
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-m", CONDITIONS[cond]],
        env=env, cwd="/opt/mutap", capture_output=True, text=True, timeout=7200,
    )
    return {
        "rc": proc.returncode,
        "minutes": round((time.monotonic() - t0) / 60, 1),
        "at": datetime.now(timezone.utc).isoformat(),
        "tail": (proc.stdout or "")[-800:],
        "err": (proc.stderr or "")[-400:] if proc.returncode != 0 else "",
    }


def main() -> int:
    if not PARTITION_SEED.strip():
        print("ERROR: empty partition seed. Refusing to run the grid without the "
              "signal/eval split -- that is the pre-F7 design in which B is scored "
              "on the mutants it was shown (FASE_7 §1.2).", file=sys.stderr)
        return 2

    subjects = json.loads(SUBJECTS.read_text(encoding="utf-8"))["subjects"]
    if SUBSET:
        subjects = [s for s in subjects if f"{s['class']}.{s['method']}" in SUBSET]
        missing = SUBSET - {f"{s['class']}.{s['method']}" for s in subjects}
        if missing:
            print(f"ERROR: not in the frozen subject set: {sorted(missing)}", file=sys.stderr)
            return 2
    ledger = load_ledger()

    if ledger.get("partition_seed") != PARTITION_SEED:
        print(f"ERROR: ledger was built with seed {ledger.get('partition_seed')}, "
              f"but MUTAP_PARTITION_SEED is {PARTITION_SEED}. Mixing seeds would mean "
              f"different subjects scored on differently-drawn halves.", file=sys.stderr)
        return 2

    # A dead model server is not an experimental result. Without this check a
    # grid burns through cells recording connection errors as failures, which is
    # what happened when ollama was down for part of the generalisation arm: 12
    # cells "failed" and had to be told apart from real ones afterwards.
    try:
        from mutap_java.llm import make_llm
        make_llm().complete("You reply in one word.", "Say PONG")
    except Exception as e:
        print(f"ERROR: the configured LLM is not reachable ({e}). Refusing to start: "
              f"cells would be recorded as experimental failures when the cause is "
              f"the server being down.", file=sys.stderr)
        return 3

    cells = [(s, c, r) for s in subjects for c in ONLY for r in range(1, REPETITIONS + 1)]
    todo = [x for x in cells if cell_key(*x) not in ledger["cells"]]
    print(f"== F7 grid: {len(subjects)} subjects x {ONLY} x {REPETITIONS} reps "
          f"= {len(cells)} cells   [model {MODEL}] ==")
    print(f"   partition seed {PARTITION_SEED}; {len(cells) - len(todo)} already done, "
          f"{len(todo)} to run\n", flush=True)

    for i, (subj, cond, rep) in enumerate(todo, 1):
        key = cell_key(subj, cond, rep)
        print(f"[{i}/{len(todo)}] {cond} rep{rep}  {subj['class']}.{subj['method']}",
              flush=True)
        try:
            res = run_cell(subj, cond, rep)
        except subprocess.TimeoutExpired:
            res = {"rc": -1, "minutes": 120.0, "at": datetime.now(timezone.utc).isoformat(),
                   "tail": "", "err": "timeout"}
        ledger["cells"][key] = res
        save_ledger(ledger)
        status = "ok" if res["rc"] == 0 else f"FAILED rc={res['rc']}"
        print(f"        {status} in {res['minutes']} min", flush=True)

    done = ledger["cells"]
    failed = [k for k, v in done.items() if v["rc"] != 0]
    print(f"\n== grid: {len(done)} cells recorded, {len(failed)} failed ==")
    for k in failed[:20]:
        print(f"   FAILED {k}: {done[k].get('err','')[:120]}")
    print(f"   ledger -> {LEDGER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
