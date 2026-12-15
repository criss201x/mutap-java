# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_FIXPOINT`
- proposals: 3 proposed, 0 accepted, 0 dropped as already present
- intervention rate: 0.0

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to validate the input strictly, but there is no assertion checking if the language code is lowercase.
  - **assertion:** `assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("EN_gb"));`
- **dimension:** `edge_case`
  - **issue:** The method handles empty strings, but there is no assertion for a string with only one character that is not an underscore.
  - **assertion:** `try { LocaleUtils.toLocale("a"); fail("Expected IllegalArgumentException for input 'a'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); };`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for invalid format with a missing underscore is too weak, as it does not specify the exact position of the missing underscore.
  - **assertion:** `try { LocaleUtils.toLocale("enGB"); fail("Expected IllegalArgumentException for input 'enGB'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); assertEquals(6, e.getMessage().length()); };`

  Trunk outcome (behavior repair):
  - `assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("EN_gb"));` -> **DISCARD**

