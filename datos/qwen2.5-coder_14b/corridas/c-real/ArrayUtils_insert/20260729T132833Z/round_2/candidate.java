@Test
public void test_critic_round_2() {
    assertNull("Result should be null when both original array and values are null", ArrayUtils.insert(0, null, (boolean[]) null));
    assertArrayEquals("Result should have correct elements", new boolean[]{false, true, true, false, true}, ArrayUtils.insert(0, originalArray, valuesToInsert));
}