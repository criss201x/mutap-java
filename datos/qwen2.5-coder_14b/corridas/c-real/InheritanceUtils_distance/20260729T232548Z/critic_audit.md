# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_REDUNDANT_AFTER_REPAIR`
- proposals: 15 proposed, 8 accepted, 6 dropped as already present
- intervention rate: 0.5333333333333333

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover cases where one of the classes is null, but they do not explicitly test the case where both classes are non-null but not related.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types directly. The current assertions do not test with primitive types or their corresponding wrapper classes.
  - **assertion:** `assertEquals(0, InheritanceUtils.distance(int.class, int.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for Integer.class and Number.class checks that the distance is 1, but it does not verify that the method correctly handles multiple inheritance scenarios or more complex class hierarchies.
  - **assertion:** `assertEquals(3, InheritanceUtils.distance(ArrayList.class, Object.class));`

  Trunk outcome (behavior repair):
  - `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));` -> **KEEP**
  - `assertEquals(0, InheritanceUtils.distance(int.class, int.class));` -> **KEEP**
  - `assertEquals(3, InheritanceUtils.distance(ArrayList.class, Object.class));` -> **KEEP**

## Round 2

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions do not check for all possible cases where the classes are not related.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types and their wrapper classes. The current assertions do not cover this edge case.
  - **assertion:** `assertEquals(1, InheritanceUtils.distance(Integer.class, Integer.TYPE));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));` is too weak because it does not specify the exact reason for the -1 return value (not related classes). A more specific test case would be needed to ensure that the method correctly identifies unrelated classes.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`

  Trunk outcome (behavior repair):
  - `assertEquals(1, InheritanceUtils.distance(Integer.class, Integer.TYPE));` -> **REWRITE** (new value: `-1`)

  2 of these were already in the suite and were dropped (no-reuse rule).

## Round 3

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover cases where one of the classes is null, but they do not explicitly test the case where both classes are non-null but not related.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types and their corresponding wrapper classes explicitly. The current assertions do not test the relationship between a primitive type and its wrapper class.
  - **assertion:** `assertEquals(0, InheritanceUtils.distance(Integer.TYPE, Integer.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));` is too weak because it does not specify the exact reason for the -1 return value (not related vs. one of them being null). However, since this is already covered by another test case, we focus on other areas.
  - **assertion:** `assertEquals(-1, InheritanceUtils.distance(null, null));`

  Trunk outcome (behavior repair):
  - `assertEquals(0, InheritanceUtils.distance(Integer.TYPE, Integer.class));` -> **REWRITE** (new value: `-1`)
  - `assertEquals(-1, InheritanceUtils.distance(null, null));` -> **KEEP**

  1 of these were already in the suite and were dropped (no-reuse rule).

## Round 4

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover these cases, but they do not explicitly check for the case where the child is a subclass of the parent multiple generations removed.
  - **assertion:** `assertEquals(3, InheritanceUtils.distance(ArrayList.class, Collection.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types and their corresponding wrapper classes explicitly. The current assertions do not cover the case where a primitive type is compared with its wrapper class.
  - **assertion:** `assertEquals(0, InheritanceUtils.distance(Integer.TYPE, Integer.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion `assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));` is too weak because it only checks that the result is -1 without specifying why. It does not differentiate between unrelated classes and null inputs.
  - **assertion:** `assertTrue(InheritanceUtils.distance(String.class, Runnable.class) == -1 && InheritanceUtils.distance(null, String.class) == -1);`

  Trunk outcome (behavior repair):
  - `assertEquals(3, InheritanceUtils.distance(ArrayList.class, Collection.class));` -> **REWRITE** (new value: `-1`)
  - `assertTrue(InheritanceUtils.distance(String.class, Runnable.class) == -1 && InheritanceUtils.distance(null, String.class) == -1);` -> **KEEP**

  1 of these were already in the suite and were dropped (no-reuse rule).

## Round 5

- **dimension:** `postcondition`
  - **issue:** The method promises to return -1 if either class is null or if the classes are not related as child and parent. The current assertions cover these cases, but they do not explicitly check for the case where the child is a subclass of the parent multiple generations removed.
  - **assertion:** `assertEquals(3, InheritanceUtils.distance(ArrayList.class, Collection.class));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle primitive types and their corresponding wrapper classes. The current assertions do not cover this edge case.
  - **assertion:** `assertEquals(0, InheritanceUtils.distance(Integer.TYPE, Integer.class));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion in test_critic_round_4 checks that the distance between ArrayList and Collection is -1, but it does not specify why this should be the case. A more discriminative assertion would check the actual inheritance hierarchy.
  - **assertion:** `assertEquals(2, InheritanceUtils.distance(ArrayList.class, Collection.class));`

  Trunk outcome (behavior repair):
  - `assertEquals(2, InheritanceUtils.distance(ArrayList.class, Collection.class));` -> **REWRITE** (new value: `-1`)

  Trunk outcome: survived compile-repair and behavior repair, but the repaired text is byte-identical to an assertion already accepted in an earlier round (e.g. a FLIP corrected a wrong guess into something already present) -- dropped rather than appended as a duplicate @Test method.

  2 of these were already in the suite and were dropped (no-reuse rule).

