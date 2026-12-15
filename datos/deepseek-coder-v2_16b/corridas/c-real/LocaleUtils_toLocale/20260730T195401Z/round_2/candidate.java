@Test
public void test_critic_round_2() {
    assertEquals('en', locale.getLanguage());
assertEquals('US', locale.getCountry());
    assertEquals(StringUtils.EMPTY, locale.getLanguage());
assertEquals(StringUtils.EMPTY, locale.getCountry());
    assertNull(LocaleUtils.toLocale(null));
}