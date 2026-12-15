```java
@Test
public void test_mutated_version_detection() {
    String pattern = " a!b";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(2, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertTrue(optionA.isRequired()); // This should be false in the mutated version
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertFalse(optionB.isRequired());
    assertNull(optionB.getType());
}
```