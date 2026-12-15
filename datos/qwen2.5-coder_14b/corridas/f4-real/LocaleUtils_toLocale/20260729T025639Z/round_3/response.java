```java
@Test
public void test_mutated_version_detection() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
```