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
    public void test_condition_a() {
        Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
        
        Locale expected = new Locale("", "");
        Assert.assertEquals("toLocale should return a Locale with empty language and country", expected, LocaleUtils.toLocale(""));
        
        LocaleUtils.toLocale("en_GB#");
        LocaleUtils.toLocale("en001");
        LocaleUtils.toLocale("En_GB");
        LocaleUtils.toLocale("en_Gb");
        LocaleUtils.toLocale("en_G");
        
        expected = new Locale("en");
        Assert.assertEquals("toLocale should return a Locale with language 'en'", expected, LocaleUtils.toLocale("en"));
        
        expected = new Locale("en", "GB");
        Assert.assertEquals("toLocale should return a Locale with language 'en' and country 'GB'", expected, LocaleUtils.toLocale("en_GB"));
        
        expected = new Locale("en", "GB", "xxx");
        Assert.assertEquals("toLocale should return a Locale with language 'en', country 'GB', and variant 'xxx'", expected, LocaleUtils.toLocale("en_GB_xxx"));
    }
}
