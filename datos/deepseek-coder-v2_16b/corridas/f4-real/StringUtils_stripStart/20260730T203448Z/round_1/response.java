 ```java
@Test
public void test_round_0() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    // The following test will fail on the mutated version because it expects strLen to be > 0, but the new condition is <= 0
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
}
```