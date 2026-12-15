@Test
public void test_condition_a() {
Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-z"));
Assert.assertEquals("helo", CharSetUtils.squeeze("hellooo", "o"));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}