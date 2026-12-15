@Test
public void test_critic_round_1() {
    assertEquals("en", localeUnderTest.getLanguage());
assertEquals("GB", localeUnderTest.getCountry());
    assertThrows(IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));
    assertEquals("en", localeUnderTest.getLanguage());
assertEquals("GB", localeUnderTest.getCountry());
}