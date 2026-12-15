```java
@Test
public void testSqueeze() {
    // Test null input string
    assertNull(CharSetUtils.squeeze(null, "a-z"));
    
    // Test empty input string
    assertEquals("", CharSetUtils.squeeze("", "a-z"));
    
    // Test null set
    assertEquals("hello", CharSetUtils.squeeze("hello", (String[]) null));
    
    // Test empty set
    assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    
    // Test squeezing characters in the set
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    
    // Test no characters to squeeze
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}
```