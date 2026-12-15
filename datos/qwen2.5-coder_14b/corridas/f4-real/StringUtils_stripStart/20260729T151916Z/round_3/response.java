```java
@Test
public void test_stripStart_mutated() {
    // Test with a string that consists entirely of characters to strip
    assertEquals("", StringUtils.stripStart("xyxyx", "xyz"));
    
    // This test should fail on the mutated version because it changes the condition in the while loop
    // from 'start != strLen' to 'start < strLen', which can lead to an IndexOutOfBoundsException.
}
```