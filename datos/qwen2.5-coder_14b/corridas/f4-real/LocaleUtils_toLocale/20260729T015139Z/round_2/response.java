```java
@Test
public void test_mutated_version_detection() {
    // Test invalid format - underscore followed by two characters and no country or variant
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
```