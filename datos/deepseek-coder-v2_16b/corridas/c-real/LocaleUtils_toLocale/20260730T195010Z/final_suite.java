package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Assert;
import org.junit.Test;
import java.util.Locale;
import static org.junit.jupiter.api.Assertions.*;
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
        Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
        Locale locale = LocaleUtils.toLocale("");
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getLanguage());
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getCountry());
        LocaleUtils.toLocale("en_GB#");
        LocaleUtils.toLocale("en");
        LocaleUtils.toLocale("en_");
        LocaleUtils.toLocale("EN_GB");
        LocaleUtils.toLocale("en_gB");
        LocaleUtils.toLocale("en-GB");
        locale = LocaleUtils.toLocale("en");
        locale = LocaleUtils.toLocale("en_GB");
        locale = LocaleUtils.toLocale("en_GB_xxx");
    }
}
