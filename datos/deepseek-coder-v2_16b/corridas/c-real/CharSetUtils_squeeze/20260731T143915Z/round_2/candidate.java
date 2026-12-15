@Test
public void test_critic_round_2() {
    assertEquals('helo', CharSetUtils.squeeze('hello', 'k-p'));
    assertEquals('hello', CharSetUtils.squeeze('hello', ''));
    assertNotNull(CharSetUtils.squeeze('hello', 'a-e'));
}