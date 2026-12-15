@Test
public void test_critic_round_1() {
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
    assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}