@Test
public void test_condition_a() {
Assert.assertNull(StringUtils.stripStart(null, null));
Assert.assertEquals("", StringUtils.stripStart("", ""));
Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
        Assert.assertEquals("abc", StringUtils.stripStart("abc", "xyz"));
Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", "xyz"));
Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", ""));
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", "xyz"));
Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
        Assert.assertEquals(" abc", StringUtils.stripStart(" yxabc", "xyz"));
}