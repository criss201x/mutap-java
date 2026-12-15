@Test
public void test_critic_round_1() {
    assertEquals('Expected one option', 1, options1.getOptions().size());
    assertNull('Pattern should be null', PatternOptionBuilder.parsePattern(null));
    assertFalse('Option should have a single argument', options1.getOption('f').hasArg());
}