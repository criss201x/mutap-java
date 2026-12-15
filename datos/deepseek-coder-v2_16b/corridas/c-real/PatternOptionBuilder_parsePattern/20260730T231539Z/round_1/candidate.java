@Test
public void test_critic_round_1() {
    assertEquals('Expected one option', 1, options2.getOptions().size());
    assertNull('Expected null for invalid pattern', PatternOptionBuilder.parsePattern(null));
    assertFalse('Option should have a single argument', options3.getOption('f').hasArg());
}