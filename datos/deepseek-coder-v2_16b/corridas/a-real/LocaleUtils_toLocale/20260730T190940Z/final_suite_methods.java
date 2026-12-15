@Test
    public void test_condition_a() {
        Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
        
        Locale expected = new Locale("", "");
        Assert.assertEquals("toLocale should return a Locale with empty language and country", expected, LocaleUtils.toLocale(""));
        
        Locale locale1 = LocaleUtils.toLocale("en_GB#");
        Locale locale2 = LocaleUtils.toLocale("en001");
        Locale locale3 = LocaleUtils.toLocale("En_GB");
        Locale locale4 = LocaleUtils.toLocale("en_Gb");
        Locale locale5 = LocaleUtils.toLocale("en_GB_xxx_extra");
        Locale locale6 = LocaleUtils.toLocale("en-GB_xxx");
        
        expected = new Locale("en", "GB");
        Assert.assertEquals("toLocale should return the correct Locale for valid format without variant", expected, LocaleUtils.toLocale("en_GB"));
        
        expected = new Locale("en", "GB", "xxx");
        Assert.assertEquals("toLocale should return the correct Locale for valid format with variant", expected, LocaleUtils.toLocale("en_GB_xxx"));
    }