@Test
public void test_critic_round_1() {
    assertNotSame("Result should be a new array", originalArray, result1);
    boolean[] result8 = ArrayUtils.insert(3, originalArray, new boolean[]{false}); assertEquals("Result should have 4 elements", 4, result8.length); assertTrue("Fourth element should be false", !result8[3]);
    assertArrayEquals("Result should match expected values", new boolean[]{false, true, true, false, true}, result1);
}