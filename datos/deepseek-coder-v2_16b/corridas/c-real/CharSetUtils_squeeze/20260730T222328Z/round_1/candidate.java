@Test
public void test_critic_round_1() {
    assertEquals("", CharSetUtils.squeeze("", "k-p"));
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}