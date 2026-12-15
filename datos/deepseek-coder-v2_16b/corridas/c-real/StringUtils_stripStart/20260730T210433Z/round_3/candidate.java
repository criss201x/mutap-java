@Test
public void test_critic_round_3() {
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    assertEquals("", StringUtils.stripStart("", ""));
Assert.assertNull(StringUtils.stripStart(null, null));
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}