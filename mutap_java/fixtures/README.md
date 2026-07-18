# Fixtures — canned LLM outputs

Deterministic Java test methods returned by `FixtureLLM` (see `../llm.py`). They let
the whole harness (Maven exec, Surefire parsing, mutation, behavior repair, loop) be
built and verified with no real model and no cost, before any provider is chosen.

- One `<name>.java` per focal method; `FixtureLLM` routes to it when `<name>` appears
  in the prompt (or via the `MUTAP_FIXTURE` env override).
- `default.java` is the fallback when nothing matches.
- Content is the raw test method (as the facade returns it after any fence-stripping),
  not a fenced code block.

`isNumber.java` is the seed oracle for the primary subject `Strings.isNumber` (Zappos);
it deliberately mixes true/false cases so later phases can watch mutants of the loop
being killed differentially.
