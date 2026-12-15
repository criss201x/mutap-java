@Test
public void test_critic_round_1() {
    assertNotNull(PatternOptionBuilder.parsePattern(pattern));
    assertEquals(0, PatternOptionBuilder.parsePattern(null).getOptions().size());
    assertNull(options.getOption("b").getType());
}