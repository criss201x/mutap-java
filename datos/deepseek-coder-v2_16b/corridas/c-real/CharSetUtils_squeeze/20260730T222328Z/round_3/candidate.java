@Test
public void test_critic_round_3() {
    assertEquals(null, CharSetUtils.squeeze(null, "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", null));
}