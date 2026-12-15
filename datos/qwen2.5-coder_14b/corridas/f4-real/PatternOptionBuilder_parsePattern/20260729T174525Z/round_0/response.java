```java
@Test
public void testParsePattern() {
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
}
```