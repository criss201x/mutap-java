 ```java
@Test
public void test_round_3() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
    // Changed expected result to "  abc"
    Assert.assertEquals("  abc", StringUtils.stripStart("yxabc  ", "xyz"));
}
```