@Test
public void test_critic_round_1() {
    assertEquals(0x123456789ABCDEF0L, Conversion.intArrayToLong(new int[]{0x12345678, 0x9ABCDEF0}, 0, 0L, 0, 2));
    assertEquals(123456789L, Conversion.intArrayToLong(new int[]{123456789}, 0, 0L, 0, 1));
}