 ```java
@Test
public void test_round_2() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
    Assert.assertEquals("  abc", StringUtils.stripStart("  abc", null)); // This should fail on the mutated version
    Assert.assertEquals("abc ", StringUtils.stripStart(" abc ", null)); // This should pass on both versions
    Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}
```