@Test
public void test_critic_round_3() {
    assertEquals(null, StringUtils.stripStart(null, null));
    assertEquals("", StringUtils.stripStart("", "a"));
    assertEquals("abc", StringUtils.stripStart("  abc", null));
}