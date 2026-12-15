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
String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, null));
}

@Test
public void test_condition_a_4() {
String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, ""));
}

@Test
public void test_condition_a_5() {
String str = "hello";
        String set = "k-p";
        Assert.assertEquals("helo", CharSetUtils.squeeze(str, set));
}

@Test
public void test_condition_a_6() {
String str = "hello";
        String set = "a-e";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, set));
}