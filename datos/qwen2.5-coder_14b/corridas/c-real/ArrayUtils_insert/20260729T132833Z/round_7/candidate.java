@Test
public void test_critic_round_7() {
    boolean[] result13 = ArrayUtils.insert(3, originalArray, valuesToInsert); assertEquals("Result should have 5 elements", 5, result13.length); assertTrue("Fourth element should be false", !result13[3]); assertTrue("Fifth element should be true", result13[4]);
}