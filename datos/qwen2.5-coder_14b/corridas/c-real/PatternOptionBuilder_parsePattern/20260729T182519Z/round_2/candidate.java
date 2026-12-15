@Test
public void test_critic_round_2() {
    assertEquals("a", options.getOptions().get(0).getOpt());
    assertThrows(IllegalArgumentException.class, () -> PatternOptionBuilder.parsePattern(null));
    assertEquals(String.class, options.getOption("b").getType());
}