@Test
public void test_critic_round_1() {
    assertEquals("", CharSetUtils.squeeze(str, "k-p"));
    assertNull(CharSetUtils.squeeze(null, "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}