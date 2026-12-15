@Test
public void test_critic_round_3() {
    boolean[] result9 = ArrayUtils.insert(3, originalArray, valuesToInsert); assertEquals("Result should have 5 elements", 5, result9.length); assertTrue("Fourth element should be false", !result9[3]); assertTrue("Fifth element should be true", result9[4]);
    boolean[] result10 = ArrayUtils.insert(2, originalArray, valuesToInsert); assertArrayEquals("Result should have correct elements", new boolean[]{true, false, false, true, true}, result10);
}