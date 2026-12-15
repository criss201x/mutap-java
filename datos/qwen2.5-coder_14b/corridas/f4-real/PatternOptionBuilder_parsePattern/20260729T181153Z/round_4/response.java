```java
@Test
public void test_detect_mutation() {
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
    String patternWithSpecialChar = "a!b";
    Options optionsWithSpecialChar = PatternOptionBuilder.parsePattern(patternWithSpecialChar);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpecialChar.getOptions().size());

    // Check option 'a'
    Option optionAWithSpecialChar = optionsWithSpecialChar.getOption("a");
    assertNotNull(optionAWithSpecialChar);
    assertTrue(optionAWithSpecialChar.isRequired()); // This should be false in the original method and true in the mutated method
    assertNull(optionAWithSpecialChar.getType());

    // Check option 'b'
    Option optionBWithSpecialChar = optionsWithSpecialChar.getOption("b");
    assertNotNull(optionBWithSpecialChar);
    assertFalse(optionBWithSpecialChar.isRequired());
    assertNull(optionBWithSpecialChar.getType());
}
```