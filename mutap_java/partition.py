"""Disjoint signal/evaluation partition of a frozen mutant set (F7, D7.4/D7.5).

Why this exists: through F6, the same mutant set was BOTH the strengthening
signal for condition B and the measuring instrument for all three conditions.
Verified in F5's raw data -- B's five seeds are a subset of the 31 measured
mutants -- so B was scored on the very mutants it had been shown, while C was
scored on mutants it never saw. The comparison favoured B by construction.

This module splits the set in two once, deterministically, before any condition
runs:

    M_signal  -- only B may draw seeds from it; B also measures over it inside
                 the loop, since it needs to know which of its own seeds are
                 still alive to pick the next one.
    M_eval    -- the reported score, for A, B and C alike, comes only from here.
                 It is never shown to any condition.

Stratification is not cosmetic. Assigning at random would let one branch of the
focal method land entirely on one side, so the two halves would no longer be
measuring comparable things. Strata are (operator, line): each stratum is split
independently, which keeps both halves comparable in operator mix and in which
regions of the code they cover.

Pure and host-testable: no I/O, no Maven, no LLM. See FASE_7_ESCALA_Y_PARTICION.md §4.
"""
from __future__ import annotations

import random
from collections import defaultdict

#: A method yielding fewer than this many compiling mutants is not worth
#: partitioning: both halves would be too small to measure anything. Such a
#: subject is excluded from the F7 set rather than split (FASE_7 §8).
MIN_MUTANTS_TO_PARTITION = 10


def stratum_key(mutant: dict) -> tuple:
    """(operator, line) -- what must stay balanced across the two halves."""
    return (mutant.get("operator"), mutant.get("line"))


def partition(
    mutants: list[dict],
    seed: int,
    eval_fraction: float = 0.5,
) -> tuple[list[dict], list[dict]]:
    """Split `mutants` into (signal, evaluation), disjoint and stratified.

    Deterministic given the same `mutants` (in the same order), `seed` and
    `eval_fraction`, so a run is reproducible from the seed recorded in its
    meta.json.

    Odd-sized strata cannot split evenly. Rather than always rounding the same
    way -- which would systematically bias one half on methods made of many
    small strata -- the leftover of each stratum is assigned by alternating,
    starting from a side that itself depends on the seed.
    """
    if not 0.0 < eval_fraction < 1.0:
        raise ValueError(f"eval_fraction must be strictly between 0 and 1, got {eval_fraction}")

    rng = random.Random(seed)

    by_stratum: dict[tuple, list[dict]] = defaultdict(list)
    for m in mutants:
        by_stratum[stratum_key(m)].append(m)

    signal: list[dict] = []
    evaluation: list[dict] = []
    # Alternates on every stratum that splits unevenly, so the rounding does not
    # always favour the same side.
    leftover_to_eval = rng.random() < 0.5

    for key in sorted(by_stratum, key=lambda k: (str(k[0]), k[1] if k[1] is not None else -1)):
        group = list(by_stratum[key])
        rng.shuffle(group)
        exact = len(group) * eval_fraction
        n_eval = int(exact)
        if n_eval != exact:  # this stratum does not divide evenly
            if leftover_to_eval:
                n_eval += 1
            leftover_to_eval = not leftover_to_eval
        evaluation.extend(group[:n_eval])
        signal.extend(group[n_eval:])

    return signal, evaluation


def partition_signal_set(signal_set: dict, seed: int, eval_fraction: float = 0.5) -> dict:
    """Add the partition to a signal set built by `mutation.build_signal_set`.

    Returns a NEW dict; the input is not mutated. The `mutants` key is left
    untouched (it remains the full frozen set, which is what the mutant files on
    disk correspond to), and two id lists are added alongside it, so nothing
    that already reads `signal_set["mutants"]` changes meaning.
    """
    mutants = signal_set["mutants"]
    sig, ev = partition(mutants, seed=seed, eval_fraction=eval_fraction)
    out = dict(signal_set)
    out["partition"] = {
        "seed": seed,
        "eval_fraction": eval_fraction,
        "signal_ids": [m["id"] for m in sig],
        "eval_ids": [m["id"] for m in ev],
        "n_signal": len(sig),
        "n_eval": len(ev),
        "partitionable": len(mutants) >= MIN_MUTANTS_TO_PARTITION,
    }
    return out


def select(signal_set: dict, which: str) -> list[dict]:
    """The mutant entries of one half, in frozen-set order.

    `which` is "signal" or "eval". Raises if the set was never partitioned --
    silently falling back to the whole set would reintroduce exactly the dual
    role this module exists to remove.
    """
    if which not in ("signal", "eval"):
        raise ValueError(f"which must be 'signal' or 'eval', got {which!r}")
    part = signal_set.get("partition")
    if part is None:
        raise ValueError(
            "signal set has no partition: refusing to fall back to the full set, "
            "which would score a condition on the mutants it was shown (F7 §1.2)"
        )
    wanted = set(part[f"{which}_ids"])
    return [m for m in signal_set["mutants"] if m["id"] in wanted]


def describe(signal_set: dict) -> dict:
    """Per-operator counts on each side -- the evidence that the split is
    balanced, for the run's artifacts and for the gate."""
    part = signal_set["partition"]
    sig_ids, ev_ids = set(part["signal_ids"]), set(part["eval_ids"])
    counts: dict = {"signal": defaultdict(int), "eval": defaultdict(int)}
    for m in signal_set["mutants"]:
        side = "signal" if m["id"] in sig_ids else "eval" if m["id"] in ev_ids else None
        if side:
            counts[side][m["operator"]] += 1
    return {"signal": dict(counts["signal"]), "eval": dict(counts["eval"])}
