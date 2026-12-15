```java
@Test
public void test_mutated_version_detection() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(3, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional test to detect the change in the mutated version
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    assertEquals(2, optionsWithSpace.getOptions().size());

    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertFalse(optionAWithSpace.isRequired()); // This should be false in the mutated version
    assertNull(optionAWithSpace.getType());

    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}
```