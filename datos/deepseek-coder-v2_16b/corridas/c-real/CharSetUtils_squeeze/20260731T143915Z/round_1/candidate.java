@Test
public void test_critic_round_1() {
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}