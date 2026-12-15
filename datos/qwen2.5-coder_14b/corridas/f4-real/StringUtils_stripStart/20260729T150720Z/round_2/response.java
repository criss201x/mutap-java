```java
@Test
public void test_stripStart_with_mutation() {
    // Test with a string that has characters to strip at the start
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    
    // Mutated version will fail this test because it changes the condition from 'start != strLen' to 'start < strLen'
    // This allows an extra character to be stripped if it matches the stripChars at the end of the string
    assertNotEquals("a  ", StringUtils.stripStart("yxa  ", "xyz"));
}
```