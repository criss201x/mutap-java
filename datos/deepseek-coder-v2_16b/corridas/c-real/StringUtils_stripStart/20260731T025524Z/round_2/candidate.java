@Test
public void test_critic_round_2() {
    assertEquals("c", StringUtils.stripStart("  abc", " "));
    assertEquals("abc", StringUtils.stripStart(null, null));
}