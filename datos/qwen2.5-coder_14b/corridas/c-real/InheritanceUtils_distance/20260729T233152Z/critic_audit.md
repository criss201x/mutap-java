# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_REDUNDANT_AFTER_REPAIR`
- proposals: 6 proposed, 3 accepted, 2 dropped as already present
- intervention rate: 0.5

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover cases where one of the classes is null, but they do not explicitly check for unrelated classes.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types. The current assertions only involve wrapper classes and do not test the behavior with primitive types.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(int.class, Integer.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for unrelated classes (String.class, Integer.class) is too weak because it only checks that the result is -1. It does not specify which class is the child and which is the parent.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(Integer.class, String.class));`

  Trunk outcome (behavior repair):
  - `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));` -> **KEEP**
  - `assertEquals(-1, InheritanceUtils.distance(int.class, Integer.class));` -> **KEEP**
  - `assertEquals(-1, InheritanceUtils.distance(Integer.class, String.class));` -> **KEEP**

## Round 2

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover cases where one of the classes is null, but they do not explicitly test the case where both classes are non-null but not related.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types and their corresponding wrapper classes. The current assertions do not test the relationship between a primitive type and its wrapper class.
  - **assertion:** `assertEquals(0, InheritanceUtils.distance(int.class, Integer.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion `assertEquals(-1, InheritanceUtils.distance(Integer.class, String.class));` is too weak because it does not specify the exact reason for the -1 return value (not related vs. one of them being null). A more specific test case would be needed to ensure that the method correctly identifies non-related classes.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(Integer.class, String.class));`

  Trunk outcome (behavior repair):
  - `assertEquals(0, InheritanceUtils.distance(int.class, Integer.class));` -> **REWRITE** (new value: `-1`)

  Trunk outcome: survived compile-repair and behavior repair, but the repaired text is byte-identical to an assertion already accepted in an earlier round (e.g. a FLIP corrected a wrong guess into something already present) -- dropped rather than appended as a duplicate @Test method.

  2 of these were already in the suite and were dropped (no-reuse rule).

