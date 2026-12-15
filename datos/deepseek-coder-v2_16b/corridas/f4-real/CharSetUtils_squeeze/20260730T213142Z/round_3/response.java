 ```java
@Test
public void test_round_3() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p")); // Expected: "helo"
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e")); // Expected: "hello"
}
```