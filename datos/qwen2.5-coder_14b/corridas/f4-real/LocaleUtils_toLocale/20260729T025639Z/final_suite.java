package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import java.util.Locale;
import org.junit.Test;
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
    // Test null input
    assertNull(LocaleUtils.toLocale(null));

    // Test empty string input
    assertEquals(new Locale("", ""), LocaleUtils.toLocale(""));

    // Test valid language only
    assertEquals(new Locale("en", ""), LocaleUtils.toLocale("en"));

    // Test valid language and country
    assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("en_GB"));

    // Test valid language, country, and variant
    assertEquals(new Locale("en", "GB", "xxx"), LocaleUtils.toLocale("en_GB_xxx"));

    // Test invalid format - too short
    try {
        LocaleUtils.toLocale("e");
        fail("Expected IllegalArgumentException for input 'e'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - missing underscore
    try {
        LocaleUtils.toLocale("enGB");
        fail("Expected IllegalArgumentException for input 'enGB'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - country not uppercase
    try {
        LocaleUtils.toLocale("en_gb");
        fail("Expected IllegalArgumentException for input 'en_gb'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - variant present but no country
    try {
        LocaleUtils.toLocale("_xxx");
        fail("Expected IllegalArgumentException for input '_xxx'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - contains '#'
    try {
        LocaleUtils.toLocale("en_GB#variant");
        fail("Expected IllegalArgumentException for input 'en_GB#variant'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}


@Test
public void test_round_1() {
    // Test invalid format - underscore only
    try {
        LocaleUtils.toLocale("_");
        fail("Expected IllegalArgumentException for input '_' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_2() {
    // Test invalid format - underscore followed by two characters and no country or variant
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_3() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_4() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_5() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_6() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab");
        fail("Expected IllegalArgumentException for input '_ab' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_7() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab_c");
        fail("Expected IllegalArgumentException for input '_ab_c' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_8() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab_c");
        fail("Expected IllegalArgumentException for input '_ab_c' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}

@Test
public void test_round_9() {
    // Test case that will fail with the mutated version but pass with the original version
    try {
        LocaleUtils.toLocale("_ab_c");
        fail("Expected IllegalArgumentException for input '_ab_c' on mutated version");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
}
