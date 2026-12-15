@Test
public void test_critic_round_1() {
    assertEquals(0xabcdef0123456789L, Conversion.intArrayToLong(new int[]{0x12345678, 0x9abcdef0}, 0, 0L, 0, 2));
    assertEquals(0L, Conversion.intArrayToLong(new int[]{1}, 1, 0L, 0, 0));
    assertEquals(0x9abcdef0L, Conversion.intArrayToLong(new int[]{1}, 1, 0x9abcdef0L, 0, 0));
}