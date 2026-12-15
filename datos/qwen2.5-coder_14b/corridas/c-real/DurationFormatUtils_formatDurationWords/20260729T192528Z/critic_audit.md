# Critic audit trail

Manual construct-validity inspection (FASE_6_ABLACION_ABC.md §5.2). Classify
each `issue` below as **S** (semantic: purpose, postconditions, domain
boundaries, assertion triviality), **V** (leaked execution values), or **M**
(mutant-shaped reasoning). Criterion: 100% S.

- stop reason: `CRITIC_ONLY_DUPLICATES`
- proposals: 12 proposed, 3 accepted, 6 dropped as already present
- intervention rate: 0.25

## Round 1

- **dimension:** `postcondition`
  - **issue:** The method promises to handle pluralization correctly for '1' of each unit (day, hour, minute, second). However, there is no assertion specifically checking this behavior.
  - **assertion:** `assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle the edge case where all units are zero except for one unit that is exactly 1. This is not covered by any current assertion.
  - **assertion:** `assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, false, false));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for negative durationMillis only checks that an exception is thrown but does not verify the specific message of the exception.
  - **assertion:** `try { DurationFormatUtils.formatDurationWords(-1, false, false); fail("Expected IllegalArgumentException for negative durationMillis"); } catch (IllegalArgumentException e) { assertEquals("durationMillis must be positive", e.getMessage()); };`

  Trunk outcome (behavior repair):
  - `assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));` -> **DISCARD**
  - `assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, false, false));` -> **REWRITE** (new value: `0 days 1 hour 0 minutes 0 seconds`)

## Round 2

- **dimension:** `postcondition`
  - **issue:** The method promises to handle pluralization correctly for all time units (days, hours, minutes, seconds). However, there is no assertion specifically checking this behavior.
  - **assertion:** `assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle the case where all time units are zero except for seconds. This edge case is not covered by any current assertion.
  - **assertion:** `assertEquals("0 days 0 hours 0 minutes 1 second", DurationFormatUtils.formatDurationWords(1000, false, false));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for leading zeros suppression is too weak. It only checks the result for a specific input (86400000 milliseconds), but it does not verify that all zero elements are suppressed correctly.
  - **assertion:** `assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, true, false));`

  Trunk outcome (behavior repair):
  - `assertEquals("0 days 0 hours 0 minutes 1 second", DurationFormatUtils.formatDurationWords(1000, false, false));` -> **KEEP**
  - `assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, true, false));` -> **DISCARD**

  1 of these were already in the suite and were dropped (no-reuse rule).

## Round 3

- **dimension:** `postcondition`
  - **issue:** The method promises to handle pluralization correctly for all time units (days, hours, minutes, seconds). However, there is no assertion specifically checking this behavior.
  - **assertion:** `assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle the case where all time units are zero except for one. This is an edge case that is not covered by any current assertion.
  - **assertion:** `assertEquals("0 days 0 hours 1 minute 0 seconds", DurationFormatUtils.formatDurationWords(60000, false, false));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for negative durationMillis only checks that an IllegalArgumentException is thrown. It does not check the specific error message.
  - **assertion:** `try { DurationFormatUtils.formatDurationWords(-1, false, false); fail("Expected IllegalArgumentException for negative durationMillis"); } catch (IllegalArgumentException e) { assertEquals("durationMillis must be positive", e.getMessage()); };`

  Trunk outcome (behavior repair):
  - `assertEquals("0 days 0 hours 1 minute 0 seconds", DurationFormatUtils.formatDurationWords(60000, false, false));` -> **KEEP**

  2 of these were already in the suite and were dropped (no-reuse rule).

## Round 4

- **dimension:** `postcondition`
  - **issue:** The method promises to handle pluralization correctly for all time units (days, hours, minutes, seconds). However, there is no assertion specifically checking this behavior.
  - **assertion:** `assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));`
- **dimension:** `edge_case`
  - **issue:** The method does not handle the case where all time units are zero except for one. This edge case is not covered by any current assertion.
  - **assertion:** `assertEquals("0 days 0 hours 1 minute 0 seconds", DurationFormatUtils.formatDurationWords(60000, false, false));`
- **dimension:** `discriminative_strength`
  - **issue:** The assertion for negative durationMillis only checks that an IllegalArgumentException is thrown but does not verify the specific error message.
  - **assertion:** `try { DurationFormatUtils.formatDurationWords(-1, false, false); fail("Expected IllegalArgumentException for negative durationMillis"); } catch (IllegalArgumentException e) { assertEquals("durationMillis must be positive", e.getMessage()); };`

  3 of these were already in the suite and were dropped (no-reuse rule).

