@Test
public void test_critic_round_1() {
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    assertNull(CharSetUtils.squeeze(null, "k-p"));
}