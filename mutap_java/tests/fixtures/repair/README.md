# Behavior-repair fixtures — frozen evidence from a real F3 gate run

Real output of `gate-f3` against `Strings.isNumber` (Zappos), not synthetic. Same
rationale as the F1/F2 frozen fixtures: protects future changes against silently
drifting from what the split/repair pipeline actually produces.

- `repairs_isnumber.jsonl` — one line per assertion of the adversarial control
  test: KEEP (correct as written), FLIP (`assertTrue`→`assertFalse`, divergent
  boolean), REWRITE (`assertEquals(true,…)`→`assertEquals(false,…)`, the real
  observed value), DISCARD (threw `StringIndexOutOfBoundsException`). This is
  the direct evidence of verification pattern 1 (PLAN_MIGRACION §9): behavior
  repair fixes divergent assertions and discards invalid ones.
- `repair_result_isnumber.json` — the full `RepairResult` (records + `iut_src` +
  `regenerate`).
- `IUT_isnumber.java` — the reconstructed method. Verified (in the gate run) to
  compile and **pass** against the pristine, unmutated `Strings.java` — the
  regression-oracle invariant the whole mechanism rests on.
