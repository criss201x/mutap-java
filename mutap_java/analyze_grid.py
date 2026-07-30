#!/usr/bin/env python3
"""Reduce F7's grid to the tables the report needs, from the run artifacts.

Written as a tool rather than done by hand because the analysis is the
deliverable and has to be reproducible: every figure in
docs/INFORME_ESCALA_F7.md should be regenerable from out/ by re-running this,
not trusted to a transcript.

Reads only runs whose meta/loop_result records a partition seed, so the reported
MS always comes from the reserved evaluation half. A run without one is pre-F7
and NOT comparable -- it is skipped rather than silently averaged in, which is
the mistake the whole phase exists to prevent (FASE_7 §1.2).

For B the number is `eval_ms` from loop_result.json (its `loop_ms` is over
M_signal, the half it was seeded from, and must never be reported); for A and C
it is `ms` from measurement.json.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from pathlib import Path

OUT = Path(os.environ.get("MUTAP_OUT_ROOT", "/opt/mutap/out"))
SUBJECTS = Path(__file__).parent / "subjects_f7.json"
DIRS = {"A": "a-real", "B": "f4-real", "C": "c-real"}
#: Which model's runs to analyse. Run directories are not namespaced by model,
#: so a second model's runs land beside the first's; without this filter the
#: generalisation runs would be averaged into the main grid's figures and the
#: result would look ordinary. Every condition records llm_model in meta.json.
MODEL = os.environ.get("MUTAP_ANALYZE_MODEL") or "qwen2.5-coder:14b"
LEDGER = OUT / ("f7_grid_ledger.json" if MODEL == "qwen2.5-coder:14b"
                else f"f7_grid_ledger_{MODEL.replace(':', '_')}.json")
#: Runs to keep per cell. Some subjects carry seeded runs made before the grid
#: (the end-to-end check on LocaleUtils, the repaired cells re-run later), so
#: taking everything would average the grid together with one-offs. Sorted by
#: timestamped directory name, the last REPS are the grid's.
REPS = int(os.environ.get("F7_REPETITIONS") or "3")


def _meta(run: Path) -> dict:
    f = run / "meta.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _seeded(run: Path) -> bool:
    """Usable for the report: partitioned AND from the model under analysis."""
    meta = _meta(run)
    if meta.get("llm_model") != MODEL:
        return False
    if meta.get("partition_seed"):
        return True
    f = run / "loop_result.json"
    if f.exists():
        try:
            return bool(json.loads(f.read_text(encoding="utf-8")).get("partition_seed"))
        except Exception:
            pass
    return False


def runs_for(cond: str, cls: str, meth: str) -> list:
    d = OUT / DIRS[cond] / f"{cls}_{meth}"
    return [p for p in sorted(d.glob("*/")) if _seeded(p)] if d.is_dir() else []


def ms_series(cond: str, cls: str, meth: str) -> list:
    out = []
    for run in runs_for(cond, cls, meth):
        if cond == "B":
            f = run / "loop_result.json"
            if f.exists():
                v = json.loads(f.read_text(encoding="utf-8")).get("eval_ms")
                if v is not None:
                    out.append(v)
        else:
            f = run / "measurement.json"
            if f.exists():
                v = json.loads(f.read_text(encoding="utf-8")).get("ms")
                if v is not None:
                    out.append(v)
    return out[-REPS:]


def killed_set(cond: str, cls: str, meth: str) -> "set | None":
    """Mutants killed in the most recent seeded run -- for the complementarity
    check, which needs identities and not just counts."""
    for run in reversed(runs_for(cond, cls, meth)):
        f = run / "measurement.json"
        if f.exists():
            pm = json.loads(f.read_text(encoding="utf-8")).get("per_mutant") or {}
            if pm:
                return {k for k, v in pm.items() if v == "KILLED"}
    return None


def main() -> int:
    subjects = json.loads(SUBJECTS.read_text(encoding="utf-8"))["subjects"]
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))["cells"] if LEDGER.exists() else {}

    complete = defaultdict(lambda: defaultdict(int))
    for key, cell in ledger.items():
        if cell["rc"] == 0:
            p = key.split("::")
            complete[p[1]][p[2]] += 1

    rows, means = [], defaultdict(list)
    for s in subjects:
        name = f"{s['class']}.{s['method']}"
        c = complete[name]
        row = {
            "subject": name, "project": s["subject"],
            "n_signal_set": s.get("n_signal_set"),
            "cells_ok": {k: c[k] for k in "ABC"},
            "complete": all(c[k] == 3 for k in "ABC"),
        }
        for cond in "ABC":
            v = ms_series(cond, s["class"], s["method"])
            row[f"ms_{cond}"] = round(sum(v) / len(v), 4) if v else None
            row[f"n_{cond}"] = len(v)
            # A mean over one measurable run out of eight is not a mean. F7's
            # generalisation arm had condition A measurable in 4 of 34 runs, and
            # an earlier version of this tool reported A=1.000 from those without
            # saying so. Require most repetitions to have produced a number.
            if len(v) >= max(2, REPS - 1) and row["complete"]:
                means[cond].append(sum(v) / len(v))
            elif v:
                row[f"ms_{cond}_unreliable"] = True
        if row["complete"]:
            b, cc = killed_set("B", s["class"], s["method"]), killed_set("C", s["class"], s["method"])
            if b is not None and cc is not None:
                row["only_B"], row["only_C"], row["both"] = len(b - cc), len(cc - b), len(b & cc)
                # The F6 headline: each condition killing something the other cannot.
                row["cross_pattern"] = bool(b - cc) and bool(cc - b)
        rows.append(row)

    done = [r for r in rows if r["complete"]]
    cross = [r for r in done if r.get("cross_pattern")]
    summary = {
        "model": MODEL,
        "cells": {"total": len(ledger), "ok": sum(1 for v in ledger.values() if v["rc"] == 0)},
        "subjects_complete": len(done), "subjects_total": len(rows),
        "note": "means exclude subjects whose condition was measurable in "
                "fewer than REPS-1 repetitions; see ms_*_unreliable",
        "mean_ms_over_reserved_half": {
            k: round(sum(v) / len(v), 4) for k, v in means.items() if v},
        "cross_pattern_subjects": [r["subject"] for r in cross],
        "b_strict_superset": [r["subject"] for r in done
                              if r.get("only_B") and not r.get("only_C")],
        "c_strict_superset": [r["subject"] for r in done
                              if r.get("only_C") and not r.get("only_B")],
        "identical_kill_sets": [r["subject"] for r in done
                                if r.get("only_B") == 0 and r.get("only_C") == 0],
        "subjects": rows,
    }
    (OUT / f"f7_analysis_{MODEL.replace(':','_')}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"== F7 grid analysis (model: {MODEL}) ==")
    print(f"   cells {summary['cells']['ok']}/{summary['cells']['total']} ok; "
          f"{len(done)}/{len(rows)} subjects complete\n")
    print(f"   {'subject':34s} {'A':>13s} {'B':>13s} {'C':>13s}  onlyB onlyC both")
    print(f"   ('?' marks a figure from too few measurable repetitions to average)")
    for r in rows:
        if not r["complete"]:
            continue
        def f(cond):
            x = r[f"ms_{cond}"]
            if x is None:
                return "     --"
            mark = "?" if r.get(f"ms_{cond}_unreliable") else " "
            return f"{x:.3f}{mark}(n={r[f'n_{cond}']})"
        print(f"   {r['subject']:34.34s} {f('A'):>13s} {f('B'):>13s} {f('C'):>13s}"
              f"  {r.get('only_B','-'):>5} {r.get('only_C','-'):>5} {r.get('both','-'):>4}")
    print(f"\n   mean MS over the RESERVED half: "
          + "  ".join(f"{k}={v:.3f}" for k, v in summary["mean_ms_over_reserved_half"].items()))
    print(f"   cross pattern (F6's headline): {len(cross)}/{len(done)} subjects")
    print(f"   B strict superset: {len(summary['b_strict_superset'])}   "
          f"C strict superset: {len(summary['c_strict_superset'])}   "
          f"identical: {len(summary['identical_kill_sets'])}")
    print(f"\n   -> {OUT / ('f7_analysis_' + MODEL.replace(':','_') + '.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
