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
  - **issue:** The method promises to return a Locale object for valid input strings or null for null input. However, the current assertions do not check if the returned Locale is correct for any specific string format (e.g., 'en_GB'). This includes checking that the language code is lowercase and the country code is uppercase.
  - **assertion:** `assertEquals('Expected valid locale to be correctly parsed', "en", resultLocale.getLanguage());
assertEquals('Expected valid locale to be correctly parsed', "GB", resultLocale.getCountry());`
- **dimension:** `edge_case`
  - **issue:** The current assertions do not cover the case where the input string is empty, which should return a Locale with both language and country set to an empty string.
  - **assertion:** `assertEquals('Expected empty string to result in new Locale("", "")', "", locale.getLanguage());
assertEquals('Expected empty string to result in new Locale("", "")', "", locale.getCountry());`
- **dimension:** `discriminative_strength`
  - **issue:** The current assertions do not effectively discriminate between valid and invalid formats, as they pass for any non-null input without specific checks.
  - **assertion:** `assertThrows('Expected IllegalArgumentException for invalid locale format', IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));`

  Trunk outcome: never compiled within the repair budget.

