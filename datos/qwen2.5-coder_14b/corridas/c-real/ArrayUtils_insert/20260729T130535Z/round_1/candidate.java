@Test
public void test_critic_round_1() {
    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(1, originalArray, valuesToInsert));
    boolean[] result8 = ArrayUtils.insert(3, originalArray, new boolean[]{false}); assertEquals("Result should have 4 elements", 4, result8.length); assertTrue("Fourth element should be false", !result8[3]);
    assertArrayEquals("First two elements should match valuesToInsert", new boolean[]{false, true}, Arrays.copyOfRange(result1, 0, 2));
}