 ```java
@Test
public void test_round_3() {
    Assert.assertNull(StringUtils.stripStart(null, null));
    Assert.assertEquals("", StringUtils.stripStart("", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    // The following test will fail on the mutated version because it expects stripChars.indexOf(str.charAt(start)) > INDEX_NOT_FOUND, but it can be false in the mutated method.
    Assert.assertEquals("  abc", StringUtils.stripStart("  abc", ""));
}
```