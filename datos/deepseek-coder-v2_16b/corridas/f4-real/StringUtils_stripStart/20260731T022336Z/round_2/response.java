 ```java
@Test
public void test_round_2() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", "xyz"));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    // Fails on the mutated version, passes on the original
    Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
}
```