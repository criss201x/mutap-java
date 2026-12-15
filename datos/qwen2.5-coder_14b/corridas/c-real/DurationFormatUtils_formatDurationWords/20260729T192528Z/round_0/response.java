```java
@Test
public void testFormatDurationWords() {
    // Test with no suppression and zero values
    assertEquals("0 days 0 hours 0 minutes 0 seconds", DurationFormatUtils.formatDurationWords(0, false, false));

    // Test with leading zeros suppressed
    assertEquals("1 day 2 hours 3 minutes 4 seconds", DurationFormatUtils.formatDurationWords(93724000, true, false));
    assertEquals("2 hours 3 minutes 4 seconds", DurationFormatUtils.formatDurationWords(86524000, true, false));

    // Test with trailing zeros suppressed
    assertEquals("1 day 2 hours 3 minutes", DurationFormatUtils.formatDurationWords(93723000, false, true));
    assertEquals("1 day 2 hours", DurationFormatUtils.formatDurationWords(93720000, false, true));

    // Test with both leading and trailing zeros suppressed
    assertEquals("2 hours 3 minutes", DurationFormatUtils.formatDurationWords(86523000, true, true));
    assertEquals("2 hours", DurationFormatUtils.formatDurationWords(86400000, true, true));

    // Test with negative durationMillis (should throw IllegalArgumentException)
    try {
        DurationFormatUtils.formatDurationWords(-1, false, false);
        fail("Expected IllegalArgumentException for negative durationMillis");
    } catch (IllegalArgumentException e) {
        assertEquals("durationMillis must be positive", e.getMessage());
    }

    // Test with pluralization
    assertEquals("1 day 1 hour 1 minute 1 second", DurationFormatUtils.formatDurationWords(90061000, false, false));
}
```