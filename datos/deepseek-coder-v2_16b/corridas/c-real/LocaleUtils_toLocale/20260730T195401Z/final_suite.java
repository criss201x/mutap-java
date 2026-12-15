package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Assert;
import org.junit.Test;
import java.util.Locale;
import org.apache.commons.lang3.StringUtils;
import org.apache.commons.lang3.LocaleUtils;
import static org.junit.Assert.*;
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
    public void test_round_0() {
        Assert.assertNull(LocaleUtils.toLocale(null));
        Locale locale = LocaleUtils.toLocale("");
        Assert.assertEquals("", locale.getLanguage());
        Assert.assertEquals("", locale.getCountry());
        try {
            LocaleUtils.toLocale("en_GB_xxx#");
            Assert.fail("Expected IllegalArgumentException was not thrown.");
        } catch (IllegalArgumentException e) {
            // Expected exception
        }
        try {
            LocaleUtils.toLocale("en");
            Assert.fail("Expected IllegalArgumentException was not thrown.");
        } catch (IllegalArgumentException e) {
            // Expected exception
        }
        locale = LocaleUtils.toLocale("en");
        locale = LocaleUtils.toLocale("en_GB");
        locale = LocaleUtils.toLocale("en_GB_xxx");
    }


@Test
    public void test_critic_round_1() {
        Locale locale = Locale.getDefault();
        assertEquals("en", locale.getLanguage());
        assertEquals("US", locale.getCountry());
        locale = LocaleUtils.toLocale("");
        Assert.assertEquals(StringUtils.EMPTY, locale.getLanguage());
        Assert.assertEquals(StringUtils.EMPTY, locale.getCountry());
        locale = LocaleUtils.toLocale("en");
        Assert.assertEquals(new Locale("en", StringUtils.EMPTY), locale);
    }
}
