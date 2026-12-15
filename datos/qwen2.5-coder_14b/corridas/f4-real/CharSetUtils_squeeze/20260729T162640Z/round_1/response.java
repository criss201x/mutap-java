```java
@Test
public void test_squeeze_with_mutation() {
    // Test case to detect the mutation where 'ch < inChars' is used instead of 'ch == inChars'
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    
    // Mutated version should fail this test case
    assertNotEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
}
```