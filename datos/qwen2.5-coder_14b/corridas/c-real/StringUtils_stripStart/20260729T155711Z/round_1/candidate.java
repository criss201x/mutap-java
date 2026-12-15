@Test
public void test_critic_round_1() {
    assertEquals("abc", StringUtils.stripStart("abc", ""));
    assertEquals("", StringUtils.stripStart("xyz", "xyz"));
    assertEquals("abc", StringUtils.stripStart("\t\n abc", null));
}