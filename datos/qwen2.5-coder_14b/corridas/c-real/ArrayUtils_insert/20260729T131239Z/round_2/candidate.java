@Test
public void test_critic_round_2() {
    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(0, originalArray, valuesToInsert));
    boolean[] result9 = ArrayUtils.insert(0, new boolean[]{}, valuesToInsert); assertEquals("Result should have 2 elements", 2, result9.length); assertTrue("First element should be false", !result9[0]); assertTrue("Second element should be true", result9[1]);
    boolean[] result1 = ArrayUtils.insert(0, originalArray, valuesToInsert); assertArrayEquals("Result should match expected", new boolean[]{false, true, false, true, true}, result1);
}