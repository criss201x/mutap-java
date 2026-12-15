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
  - **issue:** The method promises to validate the input strictly, but there is no assertion checking that the language code must be lowercase and the country code must be uppercase.
  - **assertion:** `assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("en_gb"));`
- **dimension:** `edge_case`
  - **issue:** The method handles empty strings, but there is no assertion checking the behavior with a string that has only one character.
  - **assertion:** `try { LocaleUtils.toLocale("a"); fail("Expected IllegalArgumentException for input 'a'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); };`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for invalid format with a missing country code is too weak, as it does not specify the exact input that should trigger the exception.
  - **assertion:** `try { LocaleUtils.toLocale("en_"); fail("Expected IllegalArgumentException for input 'en_'" + " with specific message"); } catch (IllegalArgumentException e) { assertEquals("Invalid locale format: en_", e.getMessage()); };`

  Trunk outcome (behavior repair):
  - `assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("en_gb"));` -> **DISCARD**

