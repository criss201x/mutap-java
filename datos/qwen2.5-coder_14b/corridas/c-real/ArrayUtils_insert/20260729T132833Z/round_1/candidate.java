@Test
public void test_critic_round_1() {
    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(1, originalArray, valuesToInsert));
    boolean[] result8 = ArrayUtils.insert(0, new boolean[]{}, valuesToInsert); assertEquals("Result should have 2 elements", 2, result8.length); assertTrue("First element should be false", !result8[0]); assertTrue("Second element should be true", result8[1]);
    assertArrayEquals("Result should match expected values", new boolean[]{false, true, true, false, true}, ArrayUtils.insert(0, originalArray, valuesToInsert));
}