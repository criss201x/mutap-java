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

public class ConversionMutapTest {
    @Test
public void test_round_0() {
    // Test with an empty source array and no integers to convert
    assertEquals(0L, Conversion.intArrayToLong(new int[0], 0, 0L, 0, 0));

    // Test with a single integer that fits within the destination long
    assertEquals(123456789L, Conversion.intArrayToLong(new int[]{123456789}, 0, 0L, 0, 1));

    // Test with multiple integers and different positions
    int[] src = {0x12345678, 0x9abcdef0};

    // Test with a partial integer at the end of the destination long
    assertEquals(0x12345678L, Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0L, 0, 1));
    assertEquals(0x1234567800000000L, Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0L, 32, 1));

    // Test with an initial value in the destination long
    assertEquals(0x9abcdef012345678L, Conversion.intArrayToLong(src, 0, 0x9abcdef0L, 0, 2));

    // Test with a single integer that partially overlaps the destination long

    // Test with an exception for too many integers to convert
    try {
        Conversion.intArrayToLong(new int[0], 0, 0L, 0, 3);
        fail("Expected IllegalArgumentException");
    } catch (IllegalArgumentException e) {
        assertEquals("(nInts-1)*32+dstPos is greater or equal to than 64", e.getMessage());
    }

    // Test with an exception for null source array
    try {
        Conversion.intArrayToLong(null, 0, 0L, 0, 1);
        fail("Expected NullPointerException");
    } catch (NullPointerException e) {
        // Expected exception
    }

    // Test with an exception for out-of-bounds source position
    try {
        Conversion.intArrayToLong(new int[]{1}, 1, 0L, 0, 1);
        fail("Expected ArrayIndexOutOfBoundsException");
    } catch (ArrayIndexOutOfBoundsException e) {
        // Expected exception
    }
}


@Test
public void test_round_1() {
    // Test with a non-empty source array and no integers to convert
    assertEquals(0L, Conversion.intArrayToLong(new int[]{1}, 0, 0L, 0, 0));

    // This test should fail on the mutated version because src.length < 0 is always false
    try {
        Conversion.intArrayToLong(new int[]{1}, 0, 0L, 0, 1);
        fail("Expected IllegalArgumentException due to src.length < 0 condition");
    } catch (IllegalArgumentException e) {
        assertEquals("(nInts-1)*32+dstPos is greater or equal to than 64", e.getMessage());
    }
}
}
