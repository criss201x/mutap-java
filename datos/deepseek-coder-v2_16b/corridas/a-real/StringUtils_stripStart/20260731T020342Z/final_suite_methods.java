@Test
public void test_condition_a_1() {
Assert.assertNull(StringUtils.stripStart(null, null));
}

@Test
public void test_condition_a_2() {
Assert.assertEquals("", StringUtils.stripStart("", ""));
}

@Test
public void test_condition_a_3() {
Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
}

@Test
public void test_condition_a_4() {
Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
}

@Test
public void test_condition_a_5() {
Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
}

@Test
public void test_condition_a_6() {
Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
}

@Test
public void test_condition_a_7() {
Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}