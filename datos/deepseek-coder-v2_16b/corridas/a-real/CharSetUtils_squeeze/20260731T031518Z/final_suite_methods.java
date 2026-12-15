@Test
public void test_condition_a_1() {
Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
}

@Test
public void test_condition_a_2() {
Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
}

@Test
public void test_condition_a_3() {
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
}

@Test
public void test_condition_a_4() {
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
}

@Test
public void test_condition_a_5() {
Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
}

@Test
public void test_condition_a_6() {
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}