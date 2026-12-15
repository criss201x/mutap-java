@Test
public void test_critic_round_1() {
    Locale expected = new Locale("en", "GB"); Assert.assertEquals("toLocale should return the correct Locale for valid input", expected, LocaleUtils.toLocale("en_GB"));
    Assert.assertThrows("toLocale should throw IllegalArgumentException for invalid formats", IllegalArgumentException.class, () -> LocaleUtils.toLocale("en_GB#"));
}