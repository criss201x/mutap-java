@Test
public void test_critic_round_4() {
    boolean[] result12 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert); assertEquals("Result should have 6 elements", 6, result12.length);
    assertArrayEquals("Result should match expected", new boolean[]{true, false, true, false, true}, ArrayUtils.insert(1, originalArray, valuesToInsert));
}