@Test
public void test_critic_round_1() {
    assertEquals("abc", StringUtils.stripStart("  abc  ", null));
    assertEquals("", StringUtils.stripStart("	
 ", null));
    assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
}