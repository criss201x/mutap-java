```java
@Test
public void test_stripStart_with_empty_string() {
    // Test with an empty string that should not be stripped
    assertEquals("", StringUtils.stripStart("", "xyz"));
    
    // Test with a non-empty string that should remain unchanged
    assertEquals("abc", StringUtils.stripStart("abc", ""));
}
```