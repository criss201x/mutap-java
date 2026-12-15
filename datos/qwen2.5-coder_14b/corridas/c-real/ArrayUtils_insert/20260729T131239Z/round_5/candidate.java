@Test
public void test_critic_round_5() {
    assertNull("Result should be null when both original array and values are null", ArrayUtils.insert(0, (boolean[]) null, (boolean[]) null));
    assertTrue("First element should be true", result1[2]);
}