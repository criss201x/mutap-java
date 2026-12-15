 ```java
@Test
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // Additional test case to detect the fault:
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p")); // This should fail on the mutated version
    // Test case for the mutated method where 'ch < inChars' is changed to 'ch == lastChar'
    Assert.assertEquals("hello", CharSetUtils.squeeze("hellohello", "a-e")); // This should pass on the original method but fail on the mutated one
}
```