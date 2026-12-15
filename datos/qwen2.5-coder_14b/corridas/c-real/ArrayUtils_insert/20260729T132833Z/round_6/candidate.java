@Test
public void test_critic_round_6() {
    boolean[] result12 = ArrayUtils.insert(3, originalArray, valuesToInsert); assertEquals("Result should have 5 elements", 5, result12.length); assertTrue("Fourth element should be false", !result12[3]); assertTrue("Fifth element should be true", result12[4]);
    assertTrue("Third element should be true", result1[2]); assertTrue("Fourth element should be false", !result1[3]); assertTrue("Fifth element should be true", result1[4]);
}