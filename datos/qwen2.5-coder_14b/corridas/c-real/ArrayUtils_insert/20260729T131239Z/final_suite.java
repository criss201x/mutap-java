package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Test;
import static org.junit.Assert.*;
import org.apache.commons.lang3.ArrayUtils;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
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
public void test_critic_round_1() {
    boolean[] originalArray = {false, true, true, false, true};
    boolean[] result1 = ArrayUtils.insert(3, originalArray, new boolean[]{false});
    assertNotSame("Result should be a new array", originalArray, result1);
    boolean[] result8 = ArrayUtils.insert(3, originalArray, new boolean[]{false}); 
    assertEquals("6", 4, result8.length); 
    assertTrue("Fourth element should be false", !result8[3]);
}


@Test
public void test_critic_round_2() {
    boolean[] originalArray = {false, true, true};
    boolean[] valuesToInsert = {false, true};

    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(0, originalArray, valuesToInsert));
    boolean[] result9 = ArrayUtils.insert(0, new boolean[]{}, valuesToInsert);
    assertEquals("Result should have 2 elements", 2, result9.length);
    assertTrue("First element should be false", !result9[0]);
    assertTrue("Second element should be true", result9[1]);

    boolean[] result1 = ArrayUtils.insert(0, originalArray, valuesToInsert);
    assertArrayEquals("Result should match expected", new boolean[]{false, true, false, true, true}, result1);
}


@Test
public void test_critic_round_3() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    assertNotSame("Result should be a new array", originalArray, ArrayUtils.insert(1, originalArray, valuesToInsert));
    boolean[] result10 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert);
    assertEquals("5", 6, result10.length);

    boolean[] result11 = ArrayUtils.insert(0, originalArray, valuesToInsert);
}


@Test
public void test_critic_round_4() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};
    boolean[] result12 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert);
    assertEquals("5", 6, result12.length);
    assertArrayEquals("Result should match expected", new boolean[]{true, false, true, false, true}, ArrayUtils.insert(1, originalArray, valuesToInsert));
}


@Test
public void test_critic_round_5() {
    assertNull("Result should be null when both original array and values are null", ArrayUtils.insert(0, (boolean[]) null, (boolean[]) null));
}


@Test
public void test_critic_round_6() {
    boolean[] originalArray = {true, false, true};
    assertArrayEquals("Result should be a clone of the original array", originalArray, ArrayUtils.insert(0, originalArray, new boolean[]{}));
}


@Test
public void test_critic_round_7() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};
    boolean[] result13 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert);
    assertEquals("5", 6, result13.length);
    assertTrue("Third element should be true", result13[2]);
}


@Test
public void test_critic_round_8() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};
    
    boolean[] result14 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert);
    assertEquals("5", 6, result14.length);

    boolean[] result15 = ArrayUtils.insert(0, originalArray, valuesToInsert);
}


@Test
public void test_critic_round_9() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};
    
    boolean[] result16 = ArrayUtils.insert(originalArray.length, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result16.length);

    boolean[] result17 = ArrayUtils.insert(0, originalArray, valuesToInsert);
}
}
