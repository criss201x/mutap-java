```java
@Test
public void testStripStart() {
    // Test null input string
    assertNull(StringUtils.stripStart(null, "xyz"));
    
    // Test empty input string
    assertEquals("", StringUtils.stripStart("", "xyz"));
    
    // Test no characters to strip
    assertEquals("abc", StringUtils.stripStart("abc", ""));
    
    // Test null stripChars (strip whitespace)
    assertEquals("abc", StringUtils.stripStart("  abc", null));
    assertEquals("abc  ", StringUtils.stripStart("abc  ", null));
    assertEquals("abc ", StringUtils.stripStart(" abc ", null));
    
    // Test specific characters to strip
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}
```