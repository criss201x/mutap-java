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
  - **issue:** The method promises to return null if the input is null and a Locale object for valid inputs. However, it does not check that the returned Locale has the correct language code or country code when they are provided in the input string.
  - **assertion:** `assertEquals("en", localeUnderTest.getLanguage());
assertEquals("GB", localeUnderTest.getCountry());`
- **dimension:** `edge_case`
  - **issue:** The current assertions do not cover the case where the input string contains a '#' character, which is explicitly mentioned as an invalid format.
  - **assertion:** `assertThrows(IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion 'localeUnderTest != null' is too weak to distinguish between correct and incorrect behavior because it only checks that the result is non-null, not what specific value or type of object it should be.
  - **assertion:** `assertEquals("en", localeUnderTest.getLanguage());
assertEquals("GB", localeUnderTest.getCountry());`

  Trunk outcome: never compiled within the repair budget.

