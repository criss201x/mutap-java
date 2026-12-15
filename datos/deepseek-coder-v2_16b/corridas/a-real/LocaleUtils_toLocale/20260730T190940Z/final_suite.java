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
}
