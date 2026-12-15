 ```java
@Test
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // Additional test case to detect the fault:
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p")); // This should fail on the mutated version
}
```