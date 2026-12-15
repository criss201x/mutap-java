@Test
public void test_critic_round_8() {
    boolean[] result14 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert); assertEquals("Result should have 6 elements", 6, result14.length);
    boolean[] result15 = ArrayUtils.insert(0, originalArray, valuesToInsert); assertArrayEquals("Result should match expected", new boolean[]{false, true, false, true, true}, result15);
}