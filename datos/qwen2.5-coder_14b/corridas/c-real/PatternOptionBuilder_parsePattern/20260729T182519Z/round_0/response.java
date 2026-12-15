```java
@Test
public void testParsePattern() {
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
}
```