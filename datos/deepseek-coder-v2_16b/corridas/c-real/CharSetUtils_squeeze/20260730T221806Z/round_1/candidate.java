@Test
public void test_critic_round_1() {
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-z"));
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-z"));
}