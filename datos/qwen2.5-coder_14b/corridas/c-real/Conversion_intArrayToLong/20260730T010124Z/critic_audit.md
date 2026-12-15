# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_ONLY_DUPLICATES`
- proposals: 3 proposed, 1 accepted, 1 dropped as already present
- intervention rate: 0.3333333333333333

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to convert an array of int into a long using little-endian byte and bit ordering. However, there is no assertion checking the conversion of multiple integers with different positions in the destination long.
  - **assertion:** `assertEquals(0x123456789ABCDEF0L, Conversion.intArrayToLong(new int[]{0x12345678, 0x9ABCDEF0}, 0, 0L, 0, 2));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for the case where a single integer fits within the destination long is too weak. It only checks that the result is non-zero, but does not verify the specific value.
  - **assertion:** `assertEquals(123456789L, Conversion.intArrayToLong(new int[]{123456789}, 0, 0L, 0, 1));`
- **dimension:** `edge_case` _(rejected: no usable assertion statement)_
  - **issue:** The method does not handle the case where the source array has a length of one and srcPos is out of bounds. This edge case is not covered by any current assertion.
  - **assertion:** `try { Conversion.intArrayToLong(new int[1], 1, 0L, 0, 1); fail("Expected ArrayIndexOutOfBoundsException"); } catch (ArrayIndexOutOfBoundsException e) { // Expected exception }`

  Trunk outcome (behavior repair):
  - `assertEquals(0x123456789ABCDEF0L, Conversion.intArrayToLong(new int[] { 0x12345678, 0x9ABCDEF0 }, 0, 0L, 0, 2));` -> **DISCARD**
  - `assertEquals(123456789L, Conversion.intArrayToLong(new int[] { 123456789 }, 0, 0L, 0, 1));` -> **KEEP**

## Round 2

- **dimension:** `postcondition`
  - **issue:** The method promises to convert a range of integers into a long using little-endian byte and bit ordering. The current assertions do not check if the conversion respects this specific ordering.
  - **assertion:** `assertEquals(0x123456789ABCDEF0L, Conversion.intArrayToLong(new int[]{0x12345678, 0x9ABCDEF0}, 0, 0L, 0, 2));`
- **dimension:** `edge_case` _(rejected: no usable assertion statement)_
  - **issue:** The method does not handle the case where `srcPos` is negative. This boundary is not tested.
  - **assertion:** `try { Conversion.intArrayToLong(new int[1], -1, 0L, 0, 1); fail("Expected ArrayIndexOutOfBoundsException"); } catch (ArrayIndexOutOfBoundsException e) {}`
- **dimension:** `discriminative_strength` _(rejected: no usable assertion statement)_
  - **issue:** The assertion `assertEquals(123456789L, Conversion.intArrayToLong(new int[]{123456789}, 0, 0L, 0, 1));` is repeated in both test methods. This assertion does not provide additional strength to the test suite.
  - **assertion:** ``

  1 of these were already in the suite and were dropped (no-reuse rule).

