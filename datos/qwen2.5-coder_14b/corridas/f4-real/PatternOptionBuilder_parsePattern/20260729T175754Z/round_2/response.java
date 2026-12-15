```java
@Test
public void test_round_2() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpace.getOptions().size());

    // Check option 'a'
    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertFalse(optionAWithSpace.isRequired()); // This should be false in the original method and true in the mutated method
    assertNull(optionAWithSpace.getType());

    // Check option 'b'
    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}
```