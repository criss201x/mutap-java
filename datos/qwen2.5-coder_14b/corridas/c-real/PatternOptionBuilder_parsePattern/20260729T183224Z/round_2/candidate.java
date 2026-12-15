@Test
public void test_critic_round_2() {
    assertTrue(options.getOptions().stream().anyMatch(option -> option.getOpt().equals("a") && !option.isRequired() && option.getType() == null));
    assertThrows(NullPointerException.class, () -> PatternOptionBuilder.parsePattern(null));
    assertEquals(String.class, options.getOption("c").getType());
}