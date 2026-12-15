@Test
public void test_critic_round_1() {
    assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));
    assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, false, false));
    try { DurationFormatUtils.formatDurationWords(-1, false, false); fail("Expected IllegalArgumentException for negative durationMillis"); } catch (IllegalArgumentException e) { assertEquals("durationMillis must be positive", e.getMessage()); };
}