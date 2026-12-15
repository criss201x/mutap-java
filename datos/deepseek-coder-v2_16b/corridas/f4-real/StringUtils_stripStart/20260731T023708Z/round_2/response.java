 ```java
@Test
public void test_round_1() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    // The following test will fail on the mutated version because it expects strLen to be greater than 0, but it can be 0 in the mutated method.
    Assert.assertEquals("", StringUtils.stripStart("  abc", ""));
}
```