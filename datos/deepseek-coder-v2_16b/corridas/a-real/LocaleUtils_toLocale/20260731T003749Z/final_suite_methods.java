@Test
public void test_condition_a_1() {
Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
}

@Test
public void test_condition_a_2() {
Locale expected = new Locale("", "");
        Assert.assertEquals("toLocale should return a Locale with empty language and country", expected, LocaleUtils.toLocale(""));
}

@Test
public void test_condition_a_3() {
LocaleUtils.toLocale("en_GB#");
}

@Test
public void test_condition_a_4() {
LocaleUtils.toLocale("en001");
}

@Test
public void test_condition_a_5() {
LocaleUtils.toLocale("En_GB");
}

@Test
public void test_condition_a_6() {
LocaleUtils.toLocale("en_Gb");
}

@Test
public void test_condition_a_7() {
LocaleUtils.toLocale("en_GB_xxx_extra");
}

@Test
public void test_condition_a_8() {
LocaleUtils.toLocale("en-GB_xxx");
}

@Test
public void test_condition_a_9() {
Locale expected = new Locale("en", "GB");
        Assert.assertEquals("toLocale should return the correct Locale for valid format without variant", expected, LocaleUtils.toLocale("en_GB"));
}

@Test
public void test_condition_a_10() {
Locale expected = new Locale("en", "GB", "xxx");
        Assert.assertEquals("toLocale should return the correct Locale for valid format with variant", expected, LocaleUtils.toLocale("en_GB_xxx"));
}