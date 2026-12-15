@Test
public void test_critic_round_1() {
    assertEquals("hello", CharSetUtils.squeeze("hello", "z-a"));
    assertEquals("helo", CharSetUtils.squeeze("heelloo", "e"));
    assertEquals("helo", CharSetUtils.squeeze("heelloo", "e"));
}