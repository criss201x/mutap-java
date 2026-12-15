 ```java
@Test
public void test_round_0() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", "xyz"));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
}
```