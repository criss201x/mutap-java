@Test
public void test_critic_round_2() {
    assertEquals("0 days 0 hours 0 minutes 1 second", DurationFormatUtils.formatDurationWords(1000, false, false));
    assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, true, false));
}