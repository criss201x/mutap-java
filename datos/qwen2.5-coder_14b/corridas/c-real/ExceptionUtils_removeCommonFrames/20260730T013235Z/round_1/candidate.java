@Test
public void test_critic_round_1() {
    assertEquals(Arrays.asList(), ExceptionUtils.removeCommonFrames(new ArrayList<>(Arrays.asList()), new ArrayList<>(Arrays.asList())));
    assertEquals(Arrays.asList(), ExceptionUtils.removeCommonFrames(new ArrayList<>(Arrays.asList()), new ArrayList<>(Arrays.asList())));
}