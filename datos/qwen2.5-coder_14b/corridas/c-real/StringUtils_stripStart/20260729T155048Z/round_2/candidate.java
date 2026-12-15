@Test
public void test_critic_round_2() {
    assertEquals("abc", StringUtils.stripStart("abc", " "));
    assertEquals("abc", StringUtils.stripStart("xxabc", "x"));
}