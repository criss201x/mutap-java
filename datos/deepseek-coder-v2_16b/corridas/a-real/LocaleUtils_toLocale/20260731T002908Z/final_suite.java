package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Assert;
import org.junit.Test;
import java.util.Locale;
import java.util.List;
import java.util.ArrayList;
import java.util.LinkedList;
import java.util.Map;
import java.util.HashMap;
import java.util.TreeMap;
import java.util.AbstractMap;
import java.util.Set;
import java.util.HashSet;
import java.util.TreeSet;
import java.util.Collection;
import java.util.Collections;
import java.util.Arrays;
import java.util.Iterator;
import java.util.Comparator;

public class LocaleUtilsMutapTest {
    @Test
public void test_condition_a_1() {
Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
}

@Test
public void test_condition_a_2() {
Locale locale = LocaleUtils.toLocale("");
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getLanguage());
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getCountry());
}

@Test
public void test_condition_a_3() {
LocaleUtils.toLocale("en_GB#");
}

@Test
public void test_condition_a_4() {
LocaleUtils.toLocale("en");
}

@Test
public void test_condition_a_5() {
LocaleUtils.toLocale("en_");
}

@Test
public void test_condition_a_6() {
LocaleUtils.toLocale("EN_GB");
}

@Test
public void test_condition_a_7() {
LocaleUtils.toLocale("en_gB");
}

@Test
public void test_condition_a_8() {
LocaleUtils.toLocale("en-GB");
}

@Test
public void test_condition_a_9() {
Locale locale = LocaleUtils.toLocale("en");
        Assert.assertEquals("Expected valid short format to result in new Locale('en', '')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid short format to result in new Locale('en', '')", "", locale.getCountry());
}

@Test
public void test_condition_a_10() {
Locale locale = LocaleUtils.toLocale("en_GB");
        Assert.assertEquals("Expected valid long format to result in new Locale('en', 'GB')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid long format to result in new Locale('en', 'GB')", "GB", locale.getCountry());
}

@Test
public void test_condition_a_11() {
Locale locale = LocaleUtils.toLocale("en_GB_xxx");
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "GB", locale.getCountry());
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "xxx", locale.getVariant());
}
}
