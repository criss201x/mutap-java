#!/usr/bin/env python3
"""F7 stage-2 screening: admit a candidate by HEADROOM, not by surface.

`Strings.isNumber` is the counterexample that forces this: 35 raw mutants, and B
still saturates at 22 of 24 killable. Surface does not predict how much room the
B-vs-C contrast has. What does predict it is where the floor sits, so this runs
**condition A** -- the unrefined baseline, one LLM call -- on each candidate and
admits those that still leave room for refinement to win something. See _admit()
for the exact rule and for the correction the first screening run forced on
D7.2 as originally written.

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
#: Upper band too: a method with a huge surface costs proportionally more to
#: measure, and the grid multiplies that by conditions x repetitions.
MAX_RAW_MUTANTS = int(os.environ.get("F7_MAX_RAW", "39"))
#: At most this many candidates from one class. commons-lang would otherwise
#: contribute ten overloads of ArrayUtils.insert and call it ten subjects; the
#: point of scaling is variety of code, not of signatures over the same body.
MAX_PER_CLASS = int(os.environ.get("F7_MAX_PER_CLASS", "2"))
#: How many to actually screen. Each costs a full condition-A run, so the
#: shortlist is capped rather than screening all 176 intermediate candidates.
SHORTLIST = int(os.environ.get("F7_SHORTLIST", "20"))
#: Below this many non-problematic mutants, both halves of the partition would
#: be too small to measure anything (F7 §8, mirrors partition.MIN_MUTANTS_TO_PARTITION).
MIN_MEASURABLE = int(os.environ.get("F7_MIN_MEASURABLE", "10"))


def candidates() -> list[dict]:
    """The shortlist to screen: deduplicated, banded, and spread across classes."""
    rows = json.load(open(SURVEY, encoding="utf-8"))

    # One entry per (project, class, method): overloads share a body and would
    # otherwise crowd out genuinely different code. Keep the largest surface.
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: -r["raw_mutants"]):
        key = (r["project"], r["class"], r["method"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)

    out = [r for r in uniq if MIN_RAW_MUTANTS <= r["raw_mutants"] <= MAX_RAW_MUTANTS]
    if STATIC_ONLY:
        # D7.3: an instance method needs its receiver constructed, which the
        # frozen trunk prompt does not provide. Excluded, not worked around.
        out = [r for r in out if r.get("is_static")]

    # Spread: cap per class, then interleave classes so the shortlist does not
    # become the first N methods of StringUtils.
    by_class: dict = {}
    for r in sorted(out, key=lambda r: -r["raw_mutants"]):
        by_class.setdefault((r["project"], r["class"]), []).append(r)
    picked: list = []
    for rank in range(MAX_PER_CLASS):
        for group in sorted(by_class.values(), key=lambda g: -g[0]["raw_mutants"]):
            if rank < len(group):
                picked.append(group[rank])
    return picked[:SHORTLIST]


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
    if env.get("MUTAP_SUBJECT_SOURCE", "").strip().lower() == "d4j":
        # No dataset supplies these: the package locates the source file, and the
        # statement disambiguates overloads that share a name.
        env["MUTAP_PACKAGE"] = cand.get("package", "")
        env["MUTAP_STATEMENT"] = cand.get("statement", "")
    env.pop("MUTAP_PARTITION_SEED", None)  # screen on the whole set, by design

    proc = subprocess.run(
        [sys.executable, "-m", "mutap_java.run_a"],
        env=env, cwd="/opt/mutap", capture_output=True, text=True, timeout=3600,
    )
    row = dict(cand)
    row["run_rc"] = proc.returncode
    run_dir = latest_a_run(cand["class"], cand["method"])
    row["run_dir"] = str(run_dir) if run_dir else None

    row["compiled_at_all"] = bool(run_dir and (run_dir / "measurement.json").exists())
    # Size of the frozen signal set, independent of whether anything was
    # measurable. Needed because a subject whose suite is entirely invalid
    # reports zero measured mutants, which says nothing about how many it HAS --
    # and the partition still needs enough of them to split.
    if run_dir and (run_dir / "signal_set.json").exists():
        row["n_signal_set"] = len(
            json.loads((run_dir / "signal_set.json").read_text(encoding="utf-8"))["mutants"])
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

    _admit(row)
    return row


def _admit(row: dict) -> None:
    """Admission, corrected after the first screening run.

    D7.2 as written rejected every subject whose MS(A) was None, lumping three
    very different outcomes together -- and one of them is the most informative
    kind of subject there is. The corrected rule separates them:

      * A never compiled          -> REJECT. Round 0 of B and C is the very same
                                     generation plus compile-repair, so a subject
                                     A cannot compile is unusable for all three.
      * every mutant PROBLEMATIC  -> REJECT. Nothing is measurable for anyone.
      * A compiled but its suite  -> ADMIT. The floor is at zero, which is maximum
        violates the invariant       headroom, not absent headroom: this is exactly
                                     where behavior repair shows its worth, as
                                     MapUtils did in F6 (A would have reported a
                                     perfect 1.0 from a factually wrong suite).
      * measurable                -> reject only on SATURATION (MS(A) > BAND_HIGH).
                                     A low-but-measurable score is headroom too, so
                                     the lower bound is no longer a rejection.
    """
    ms = row.get("ms_a")
    n_measured = row.get("n_measured") or 0
    n_prob = row.get("n_problematic") or 0

    if ms is not None:
        if ms > BAND_HIGH:
            row["admitted"], row["reason"] = False, f"MS(A)={ms:.3f} > {BAND_HIGH} (saturated, no headroom)"
        elif n_measured - n_prob < MIN_MEASURABLE:
            row["admitted"], row["reason"] = False, (
                f"only {n_measured - n_prob} non-problematic mutants (< {MIN_MEASURABLE}, F7 §8)")
        else:
            row["admitted"], row["reason"] = True, f"MS(A)={ms:.3f}, headroom available"
        return

    if not row.get("compiled_at_all"):
        row["admitted"], row["reason"] = False, "A never compiled (B and C fail at round 0 too)"
    elif n_measured and n_prob == n_measured:
        row["admitted"], row["reason"] = False, f"all {n_prob} mutants PROBLEMATIC (unmeasurable)"
    elif row.get("violation_rate"):
        # Floor at zero is maximum headroom -- but only if there is a signal set
        # big enough to partition. With every method filtered out as invalid,
        # n_measured is 0 and carries no information about the subject's size,
        # so the frozen set is consulted directly. This caught
        # ConstructorUtils.getMatchingAccessibleConstructor at 8 mutants.
        n_set = row.get("n_signal_set")
        if n_set is not None and n_set < MIN_MEASURABLE:
            row["admitted"], row["reason"] = False, (
                f"only {n_set} mutants in the signal set (< {MIN_MEASURABLE}, F7 §8)")
        else:
            row["admitted"], row["reason"] = True, (
                f"A compiled but its suite violates the regression invariant -- floor at "
                f"zero, maximum headroom ({n_set} mutants in the signal set)")
    else:
        row["admitted"], row["reason"] = False, "compiled but produced no measurable outcome"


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
