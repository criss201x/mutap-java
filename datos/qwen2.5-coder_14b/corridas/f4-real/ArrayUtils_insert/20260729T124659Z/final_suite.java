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

public class ArrayUtilsMutapTest {
    @Test
public void test_round_0() {
    // Test inserting into a non-null array at various positions
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the beginning
    boolean[] result1 = ArrayUtils.insert(0, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result1.length);
    assertTrue("First element should be false", !result1[0]);
    assertTrue("Second element should be true", result1[1]);

    // Insert in the middle
    boolean[] result2 = ArrayUtils.insert(2, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result2.length);
    assertTrue("Third element should be false", !result2[2]);
    assertTrue("Fourth element should be true", result2[3]);

    // Insert at the end
    boolean[] result3 = ArrayUtils.insert(3, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result3.length);
    assertTrue("Fourth element should be false", !result3[3]);
    assertTrue("Fifth element should be true", result3[4]);

    // Test inserting into a null array
    boolean[] result4 = ArrayUtils.insert(0, null, valuesToInsert);
    assertNull("Result should be null when original array is null", result4);

    // Test inserting null values into a non-null array
    boolean[] result5 = ArrayUtils.insert(1, originalArray, (boolean[]) null);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result5);

    // Test inserting into an empty array
    boolean[] emptyArray = {};
    boolean[] result6 = ArrayUtils.insert(0, emptyArray, valuesToInsert);
    assertEquals("Result should have 2 elements", 2, result6.length);
    assertTrue("First element should be false", !result6[0]);
    assertTrue("Second element should be true", result6[1]);

    // Test inserting into a non-null array with no new values
    boolean[] result7 = ArrayUtils.insert(1, originalArray, new boolean[]{});
    assertArrayEquals("Result should be a clone of the original array", originalArray, result7);

    // Test boundary conditions for index
    try {
        ArrayUtils.insert(-1, originalArray, valuesToInsert);
        fail("Expected IndexOutOfBoundsException for negative index");
    } catch (IndexOutOfBoundsException e) {
        assertEquals("Exception message should match expected", "Index: -1, Length: 3", e.getMessage());
    }

    try {
        ArrayUtils.insert(4, originalArray, valuesToInsert);
        fail("Expected IndexOutOfBoundsException for index greater than array length");
    } catch (IndexOutOfBoundsException e) {
        assertEquals("Exception message should match expected", "Index: 4, Length: 3", e.getMessage());
    }
}


@Test
public void test_round_1() {
    boolean[] originalArray = {true, false, true};
    boolean[] emptyValues = {};

    // Insert with an empty values array at various positions
    boolean[] result1 = ArrayUtils.insert(0, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result1);

    boolean[] result2 = ArrayUtils.insert(1, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result2);

    boolean[] result3 = ArrayUtils.insert(2, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result3);

    boolean[] result4 = ArrayUtils.insert(3, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result4);
}


@Test
public void test_round_2() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the beginning with non-empty values
    boolean[] result1 = ArrayUtils.insert(0, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result1.length);
    assertTrue("First element should be false", !result1[0]);
    assertTrue("Second element should be true", result1[1]);

    // Verify that the rest of the array is correctly shifted
    assertTrue("Third element should be true", result1[2]);
    assertTrue("Fourth element should be false", !result1[3]);
    assertTrue("Fifth element should be true", result1[4]);
}


@Test
public void test_round_3() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    try {
        ArrayUtils.insert(-1, originalArray, valuesToInsert);
        fail("Expected IndexOutOfBoundsException for negative index");
    } catch (IndexOutOfBoundsException e) {
        assertEquals("Exception message should match expected", "Index: -1, Length: 3", e.getMessage());
    }
}

@Test
public void test_round_4() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the end with non-empty values
    boolean[] result1 = ArrayUtils.insert(3, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result1.length);
    assertTrue("Fourth element should be false", !result1[3]);
    assertTrue("Fifth element should be true", result1[4]);

    // Verify that the rest of the array is correctly shifted
    assertTrue("First element should be true", result1[0]);
    assertTrue("Second element should be false", !result1[1]);
    assertTrue("Third element should be true", result1[2]);
}
}
