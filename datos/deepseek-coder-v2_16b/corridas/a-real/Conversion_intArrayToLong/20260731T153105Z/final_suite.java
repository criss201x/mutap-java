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
    public void test_condition_a_1() {
        int[] src = {0x12345678, 0x9ABCDEF0};
        long expected = 0x78563412L; // Expected result for the given input
        
        long actual = Conversion.intArrayToLong(src, 0, 0L, 0, 2);
        assertEquals(expected, actual);
    }
}
