```java
@Test
public void test_invalidFormatWithUnderscoreOnly() {
    // Test invalid format - underscore only
    try {
        LocaleUtils.toLocale("_");
        fail("Expected IllegalArgumentException for input '_' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
```