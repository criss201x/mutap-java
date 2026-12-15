 ```java
@Test
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}
```