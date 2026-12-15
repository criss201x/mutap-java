@Test
public void test_critic_round_1() {
    assertEquals('Expected valid locale to be correctly parsed', "en", resultLocale.getLanguage());
assertEquals('Expected valid locale to be correctly parsed', "GB", resultLocale.getCountry());
    assertEquals('Expected empty string to result in new Locale("", "")', "", locale.getLanguage());
assertEquals('Expected empty string to result in new Locale("", "")', "", locale.getCountry());
    assertThrows('Expected IllegalArgumentException for invalid locale format', IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));
}