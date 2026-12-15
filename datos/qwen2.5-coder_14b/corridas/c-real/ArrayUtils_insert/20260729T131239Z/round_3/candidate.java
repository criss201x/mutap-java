@Test
public void test_critic_round_3() {
    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(1, originalArray, valuesToInsert));
    boolean[] result10 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert); assertEquals("Result should have 6 elements", 6, result10.length);
    boolean[] result11 = ArrayUtils.insert(0, originalArray, valuesToInsert); assertArrayEquals("Result should match expected", new boolean[]{false, true, false, true, true}, result11);
}