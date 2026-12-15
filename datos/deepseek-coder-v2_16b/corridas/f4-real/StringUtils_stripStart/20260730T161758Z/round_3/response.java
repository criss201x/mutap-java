 ```java
@Test
public void test_round_1() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc ", StringUtils.stripStart(" abc ", null));
    // The following test case will fail on the mutated version because it checks for strLen <= 0, which is not correct behavior.
    Assert.assertNotEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}
```