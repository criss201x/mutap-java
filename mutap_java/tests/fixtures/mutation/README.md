# Mutation fixtures — frozen evidence from a real F2 gate run

`signal_set_isnumber.json` and `mutation_score_isnumber.json` are an exact copy of
the artifacts produced by a real `gate-f2` run against `Strings.isNumber`
(Zappos), not synthetic data. Same rationale as
`../surefire/real_isnumber_4probes.xml` in F1: frozen real output protects future
changes (a JavaParser/Surefire/JDK upgrade, an operator-set change) against
silently drifting away from what the mutator and the harness actually produce.

- 35 mutants generated (6 relational sites × 5 ROR + 2 LCR + 1 COD + 2 INC),
  4 stillborn (all `ROR` variants of `s == null` that swap in `<`/`<=`/`>`/`>=` —
  invalid for a reference-vs-null comparison in Java), 31 measured.
- MS = 0.7407... against the FixtureLLM's seed test (`../isNumber.java`, 5
  assertions) -- not a target number, just what that specific suite achieves.
