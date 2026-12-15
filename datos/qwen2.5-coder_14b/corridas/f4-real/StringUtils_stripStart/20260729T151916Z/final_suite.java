package org.apache.commons.lang3;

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

public class StringUtilsMutapTest {
    @Test
public void test_round_0() {
    // Test null input string
    assertNull(StringUtils.stripStart(null, "xyz"));
    
    // Test empty input string
    assertEquals("", StringUtils.stripStart("", "xyz"));
    
    // Test no characters to strip
    assertEquals("abc", StringUtils.stripStart("abc", ""));
    
    // Test null stripChars (strip whitespace)
    assertEquals("abc", StringUtils.stripStart("  abc", null));
    assertEquals("abc  ", StringUtils.stripStart("abc  ", null));
    assertEquals("abc ", StringUtils.stripStart(" abc ", null));
    
    // Test specific characters to strip
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}


@Test
public void test_round_1() {
    // Test with an empty string that should not be stripped
    assertEquals("", StringUtils.stripStart("", "xyz"));
    
    // Test with a non-empty string that should remain unchanged
    assertEquals("abc", StringUtils.stripStart("abc", ""));
}


@Test
public void test_round_2() {
    // Test with a string that has characters to strip at the start
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    
    // Mutated version will fail this test because it changes the condition in the while loop
    // from 'start != strLen' to 'start < strLen', which can lead to an IndexOutOfBoundsException
    // if the string consists entirely of characters to strip.
    assertEquals("", StringUtils.stripStart("xyxyx", "xyz"));
}


@Test
public void test_round_3() {
    // Test with a string that consists entirely of characters to strip
    assertEquals("", StringUtils.stripStart("xyxyx", "xyz"));
    
    // This test should fail on the mutated version because it changes the condition in the while loop
    // from 'start != strLen' to 'start < strLen', which can lead to an IndexOutOfBoundsException.
}
}
