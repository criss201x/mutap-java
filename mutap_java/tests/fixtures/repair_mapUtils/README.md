# Behavior-repair fixtures — MapUtils.toString (2nd subject, F5 amplitude)

Real output of `gate-f5-repair` against `MapUtils.toString` (jInstagram), a
different Maven project than Zappos. Same rationale as the isNumber fixtures
in `../repair/`: protects future changes against silently drifting from what
the split/repair pipeline actually produces on a String-returning subject.

- `repairs_mapUtils.jsonl` — KEEP (correct empty-map case), REWRITE (String
  ComparisonFailure, including the **empty-string edge case**: `toString(null)`
  really returns `""`, and the repair regex correctly extracts it), DISCARD (a
  map with a null key makes `entry.getKey().toString()` NPE). This is the
  String-oracle counterpart to isNumber's boolean-oracle evidence, demonstrating
  the REWRITE path (ComparisonFailure) that isNumber's FLIP-only control test
  never exercised.
- `repair_result_mapUtils.json` — the full `RepairResult`.
- `IUT_mapUtils.java` — the reconstructed method. Verified to compile and PASS
  against the pristine `MapUtils.java`.

**Known v1 limitation, not a bug:** the discarded assertion's PREFIX statements
(`Map<String, String> bad = ...; bad.put(null, "v");`) remain in the
reconstructed method as dead code -- `AssertionRepairer` only removes assertion
statements, never prefix statements that became unused once their assertion was
discarded. Harmless (the leftover statements don't throw on their own, so the
regression-oracle invariant still holds), but worth knowing when reading
`IUT_mapUtils.java`. Fixing this would need liveness analysis across the whole
method, out of scope for what this fixture demonstrates.
