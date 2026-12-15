```java
@Test
public void test_mutated_version_detection() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab_c");
        fail("Expected IllegalArgumentException for input '_ab_c' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
```