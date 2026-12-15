@Test
public void test_critic_round_1() {
    assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("EN_gb"));
    try { LocaleUtils.toLocale("a"); fail("Expected IllegalArgumentException for input 'a'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); };
    try { LocaleUtils.toLocale("enGB"); fail("Expected IllegalArgumentException for input 'enGB'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); assertEquals(6, e.getMessage().length()); };
}