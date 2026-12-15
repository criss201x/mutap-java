# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_ONLY_DUPLICATES`
- proposals: 2 proposed, 0 accepted, 2 dropped as already present
- intervention rate: 0.0

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to remove common frames from the cause trace given two stack traces. The current assertion checks that 'Frame3' is removed from 'causeFrames', but it does not check if any other common frames are removed correctly.
  - **assertion:** `assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);`
- **dimension:** `discriminative_strength`
  - **issue:** The current assertion only checks that 'Frame3' is removed from 'causeFrames', but it does not check if any other common frames are removed correctly. The assertion should be more comprehensive to ensure all common frames are removed.
  - **assertion:** `assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);`
- **dimension:** `edge_case` _(rejected: no usable assertion statement)_
  - **issue:** The method does not handle the case where either of the input lists is empty. The current assertions do not cover this edge case.
  - **assertion:** `ExceptionUtils.removeCommonFrames(new ArrayList<>(), new ArrayList<>());`

  2 of these were already in the suite and were dropped (no-reuse rule).

