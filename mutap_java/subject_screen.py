#!/usr/bin/env python3
"""F7 stage-2 screening: admit a candidate by HEADROOM, not by surface.

`Strings.isNumber` is the counterexample that forces this: 35 raw mutants, and B
still saturates at 22 of 24 killable. Surface does not predict how much room the
B-vs-C contrast has. What does predict it is where the floor sits, so this runs
**condition A** -- the unrefined baseline, one LLM call -- on each candidate and
admits those whose MS(A) falls in a pre-registered band (D7.2):

  MS(A) < 0.30   too low: likely dominated by problematic mutants or unstable
  MS(A) > 0.75   no headroom: refinement has almost nothing left to win
  otherwise      admitted

Invokes `run_a` as a subprocess per candidate rather than reimplementing it, so
screening exercises exactly the verified condition-A path and leaves the usual
artifacts under out/a-real/. Deliberately runs WITHOUT a partition seed: the
band was defined over the whole frozen set, and difficulty is a property of the
subject, not of one half of it.

Reads out/f7_surface_survey.json (from `subject_survey.py`), writes
out/f7_screening.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

OUT_ROOT = Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))
SURVEY = OUT_ROOT / "f7_surface_survey.json"
RESULT = OUT_ROOT / "f7_screening.json"

MIN_RAW_MUTANTS = int(os.environ.get("F7_MIN_RAW", "15"))
BAND_LOW = float(os.environ.get("F7_BAND_LOW", "0.30"))
BAND_HIGH = float(os.environ.get("F7_BAND_HIGH", "0.75"))
STATIC_ONLY = os.environ.get("F7_STATIC_ONLY", "1") == "1"


def candidates() -> list[dict]:
    rows = json.load(open(SURVEY, encoding="utf-8"))
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: -r["raw_mutants"]):
        key = (r["project"], r["class"], r["method"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    out = [r for r in uniq if r["raw_mutants"] >= MIN_RAW_MUTANTS]
    if STATIC_ONLY:
        # D7.3: instance methods need the receiver constructed, which the frozen
        # trunk prompt does not provide. Excluded rather than working around it.
        out = [r for r in out if r.get("is_static")]
    return out


def latest_a_run(cls: str, meth: str) -> "Path | None":
    d = OUT_ROOT / "a-real" / f"{cls}_{meth}"
    if not d.exists():
        return None
    runs = sorted(d.glob("*/"), key=lambda p: p.name)
    return runs[-1] if runs else None


def screen_one(cand: dict) -> dict:
    env = dict(os.environ)
    env.update({
        "MUTAP_SUBJECT": cand["project"],
        "MUTAP_CLASS": cand["class"],
        "MUTAP_METHOD": cand["method"],
    })
    env.pop("MUTAP_PARTITION_SEED", None)  # screen on the whole set, by design

    proc = subprocess.run(
        [sys.executable, "-m", "mutap_java.run_a"],
        env=env, cwd="/opt/mutap", capture_output=True, text=True, timeout=3600,
    )
    row = dict(cand)
    row["run_rc"] = proc.returncode
    run_dir = latest_a_run(cand["class"], cand["method"])
    row["run_dir"] = str(run_dir) if run_dir else None

    if run_dir and (run_dir / "measurement.json").exists():
        m = json.loads((run_dir / "measurement.json").read_text(encoding="utf-8"))
        v = m["validity"]
        pm = m.get("per_mutant", {})
        row.update({
            "ms_a": m["ms"],
            "ms_a_unfiltered": m.get("ms_unfiltered"),
            "violation_rate": v.get("violation_rate"),
            "n_measured": len(pm),
            "n_killed": sum(1 for x in pm.values() if x == "KILLED"),
            "n_survived": sum(1 for x in pm.values() if x == "SURVIVED"),
            "n_problematic": sum(1 for x in pm.values() if x == "PROBLEMATIC"),
        })
    else:
        row.update({"ms_a": None, "error": (proc.stdout or "")[-600:] or (proc.stderr or "")[-600:]})

    ms = row.get("ms_a")
    if ms is None:
        row["admitted"], row["reason"] = False, "no measurement (A did not compile or crashed)"
    elif row.get("n_measured", 0) < 10:
        row["admitted"], row["reason"] = False, "fewer than 10 measurable mutants (F7 §8)"
    elif ms < BAND_LOW:
        row["admitted"], row["reason"] = False, f"MS(A)={ms:.3f} < {BAND_LOW}"
    elif ms > BAND_HIGH:
        row["admitted"], row["reason"] = False, f"MS(A)={ms:.3f} > {BAND_HIGH} (no headroom)"
    else:
        row["admitted"], row["reason"] = True, f"MS(A)={ms:.3f} in [{BAND_LOW}, {BAND_HIGH}]"
    return row


def main() -> int:
    cands = candidates()
    print(f"== F7 stage-2 screening: {len(cands)} candidates "
          f"(>={MIN_RAW_MUTANTS} raw mutants{', static only' if STATIC_ONLY else ''}) ==")
    print(f"   admission band: MS(A) in [{BAND_LOW}, {BAND_HIGH}]\n")

    results = []
    for i, c in enumerate(cands, 1):
        print(f"[{i}/{len(cands)}] {c['project'][:22]:22s} {c['class']}.{c['method']} "
              f"({c['raw_mutants']} raw)", flush=True)
        try:
            row = screen_one(c)
        except subprocess.TimeoutExpired:
            row = dict(c, ms_a=None, admitted=False, reason="timeout")
        results.append(row)
        print(f"        -> {'ADMITTED' if row['admitted'] else 'rejected'}: {row['reason']}",
              flush=True)
        RESULT.write_text(json.dumps(results, indent=2), encoding="utf-8")

    ok = [r for r in results if r["admitted"]]
    print(f"\n== {len(ok)}/{len(results)} admitted ==")
    for r in sorted(ok, key=lambda r: r["ms_a"]):
        print(f"   MS(A)={r['ms_a']:.3f}  {r['n_measured']:3d} mutants  "
              f"{r['project'][:20]:20s} {r['class']}.{r['method']}")
    print(f"\n   -> {RESULT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
