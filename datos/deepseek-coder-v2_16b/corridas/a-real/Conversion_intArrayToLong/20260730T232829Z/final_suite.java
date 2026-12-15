package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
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
    public void test_condition_a() {
        int[] src = {0x12345678, 0x9ABCDEF0};
        long expected = 0x785634129ABCDEFL;
        
        // Test with default dstInit and no shift
        assertEquals(expected, Conversion.intArrayToLong(src, 0, 0L, 0, 2));
        
        // Test with non-default dstInit and no shift
        long dstInit = 0x1111111111111111L;
        assertEquals(dstInit | expected, Conversion.intArrayToLong(src, 0, dstInit, 0, 2));
        
        // Test with shift
        int dstPos = 8;
        long shiftedExpected = (expected >> dstPos) & ~((1L << ((2 - 1) * 32 + dstPos)) - 1);
        assertEquals(shiftedExpected | dstInit, Conversion.intArrayToLong(src, 0, dstInit, dstPos, 2));
        
        // Test with invalid parameters (dstPos + nInts*32 >= 64)
        try {
            Conversion.intArrayToLong(src, 0, 0L, 8, 2);
            fail("Expected IllegalArgumentException was not thrown");
        } catch (IllegalArgumentException e) {
            // Expected exception
        }
        
        // Test with invalid parameters (nInts > src.length - srcPos)
        try {
            Conversion.intArrayToLong(src, 0, 0L, 0, 3);
            fail("Expected IllegalArgumentException was not thrown");
        } catch (IllegalArgumentException e) {
            // Expected exception
        }
    }
}
