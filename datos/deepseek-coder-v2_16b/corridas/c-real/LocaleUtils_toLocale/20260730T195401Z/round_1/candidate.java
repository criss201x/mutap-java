@Test
public void test_critic_round_1() {
    assertEquals("en", locale.getLanguage());
assertEquals("GB", locale.getCountry());
    locale = LocaleUtils.toLocale("");
Assert.assertEquals(StringUtils.EMPTY, locale.getLanguage());
Assert.assertEquals(StringUtils.EMPTY, locale.getCountry());
    locale = LocaleUtils.toLocale("en");
Assert.assertEquals(new Locale("en", StringUtils.EMPTY), locale);
}