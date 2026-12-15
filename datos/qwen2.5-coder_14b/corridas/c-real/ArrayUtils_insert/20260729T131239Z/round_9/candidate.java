@Test
public void test_critic_round_9() {
    boolean[] result16 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert); assertEquals("Result should have 5 elements", 5, result16.length);
    boolean[] result17 = ArrayUtils.insert(0, originalArray, valuesToInsert); assertArrayEquals("Result should match expected", new boolean[]{false, true, false, true, true}, result17);
}