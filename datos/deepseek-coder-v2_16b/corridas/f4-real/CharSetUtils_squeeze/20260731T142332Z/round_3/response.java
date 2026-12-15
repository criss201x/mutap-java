 ```java
@Test
public void test_round_3() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // Test case to detect the fault: should fail on the mutated version and pass on the original focal method
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}
```