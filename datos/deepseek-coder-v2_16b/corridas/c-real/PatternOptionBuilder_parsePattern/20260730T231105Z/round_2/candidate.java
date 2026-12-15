@Test
public void test_critic_round_2() {
    assertEquals(2, options4.getOptions().size());
    assertNull(PatternOptionBuilder.parsePattern(null));
    assertTrue(options5.getOption('f').isRequired());
}