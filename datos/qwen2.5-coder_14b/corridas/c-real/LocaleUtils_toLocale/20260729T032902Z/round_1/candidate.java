@Test
public void test_critic_round_1() {
    assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("en_gb"));
    try { LocaleUtils.toLocale("a"); fail("Expected IllegalArgumentException for input 'a'"); } catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("Invalid locale format")); };
    try { LocaleUtils.toLocale("en_"); fail("Expected IllegalArgumentException for input 'en_'" + " with specific message"); } catch (IllegalArgumentException e) { assertEquals("Invalid locale format: en_", e.getMessage()); };
}