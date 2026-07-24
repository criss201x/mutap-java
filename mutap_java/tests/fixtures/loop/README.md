# Loop fixtures — frozen evidence from a real F4 gate run

Real output of `gate-f4` against `Strings.isNumber` (Zappos), driven by the
deterministic ScriptedLLM (no real model). Same rationale as the F1/F2/F3 frozen
fixtures.

- `rounds_isnumber.jsonl` — one line per round: the mutant seeded, whether the
  AUT was valid, which mutants it newly killed, the killed/survived/problematic
  partition, and the Mutation Score. **This is the direct evidence of
  verification patterns 2 and 3** (PLAN_MIGRACION §9): each round injects a prior
  surviving mutant into the prompt, and MS rises monotonically round to round.
- `loop_result_isnumber.json` — stop reason (`NO_UNUSED_SURVIVORS`, i.e. Alg. 5
  line 8 exhaustion), final MS, and the full final re-measure partition.
- `final_suite_isnumber.java` — the strengthened suite: round-0 seed + four killer
  tests (rounds 2/3/5/6) + three redundant tests from the equivalent mutants
  (rounds 1/4/7).

Trajectory (matches the plan's §8 prediction exactly): MS 0.7407 -> 0.7407 ->
0.7778 -> 0.8148 -> 0.8148 -> 0.8519 -> 0.8889 -> 0.8889. Ceiling 24/27 = 0.8889,
not 1.0, because m009/m019/m032 are equivalent mutants (individually justified in
FASE_4_BUCLE.md §3); the loop stops by exhausting unused survivors.
