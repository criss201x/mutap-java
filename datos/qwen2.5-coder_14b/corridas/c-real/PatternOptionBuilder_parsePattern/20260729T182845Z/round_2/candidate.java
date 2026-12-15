@Test
public void test_critic_round_2() {
    assertEquals(3, PatternOptionBuilder.parsePattern("ab!c").getOptions().size());
    assertThrows(NullPointerException.class, () -> PatternOptionBuilder.parsePattern(null));
    assertNull(PatternOptionBuilder.parsePattern("ab!c").getOption("b").getType());
}