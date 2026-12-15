 ```java
@Test
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // The following assertion should fail on the mutated version due to different behavior with 'notInChars' comparison
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    // This assertion will pass on both versions since it does not involve 'inChars' or 'notInChars' logic
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}
```