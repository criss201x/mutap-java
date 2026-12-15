@Test
public void test_critic_round_5() {
    boolean[] result11 = ArrayUtils.insert(3, originalArray, valuesToInsert); assertEquals("Result should have 5 elements", 5, result11.length); assertTrue("Fourth element should be false", !result11[3]); assertTrue("Fifth element should be true", result11[4]);
    assertArrayEquals("Result should have correct elements", new boolean[]{true, false, false, true, true}, ArrayUtils.insert(2, originalArray, valuesToInsert));
}