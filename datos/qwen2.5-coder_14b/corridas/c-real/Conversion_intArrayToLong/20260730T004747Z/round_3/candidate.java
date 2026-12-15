@Test
public void test_critic_round_3() {
    assertEquals(0xabcdef0123456789L, Conversion.intArrayToLong(new int[]{0x12345678, 0xabcdef0}, 0, 0L, 0, 2));
}