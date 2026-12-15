# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_FIXPOINT`
- proposals: 3 proposed, 0 accepted, 1 dropped as already present
- intervention rate: 0.0

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to return a Locale object for valid input strings or null for null input. However, the current assertions do not check if the returned Locale is correct for any specific format (e.g., 'en_GB' should result in Locale('en', 'GB')). Additionally, there are no assertions checking for invalid formats.
  - **assertion:** `Locale expected = new Locale("en", "GB"); Assert.assertEquals("toLocale should return the correct Locale for valid input", expected, LocaleUtils.toLocale("en_GB"));`
- **dimension:** `edge_case`
  - **issue:** The current assertions do not cover cases where the input string is empty or has an invalid format (e.g., contains '#' or does not follow the expected pattern).
  - **assertion:** `Assert.assertThrows("toLocale should throw IllegalArgumentException for invalid formats", IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));`
- **dimension:** `discriminative_strength`
  - **issue:** The current assertions are weak because they do not differentiate between valid and invalid inputs well. For example, the assertion that checks for null input does not distinguish between a null input and a valid non-null input.
  - **assertion:** `Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));`

  Trunk outcome: never compiled within the repair budget.

  1 of these were already in the suite and were dropped (no-reuse rule).

