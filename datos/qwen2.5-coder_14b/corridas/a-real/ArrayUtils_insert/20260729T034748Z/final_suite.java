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
public void test_condition_a() {
    // Test inserting into a non-null array at various positions
    boolean[] array = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the beginning
    boolean[] result = ArrayUtils.insert(0, array, valuesToInsert);
    assertEquals(new boolean[]{false, true, true, false, true}, result);

    // Insert in the middle
    result = ArrayUtils.insert(2, array, valuesToInsert);
    assertEquals(new boolean[]{true, false, false, true, true, true}, result);

    // Insert at the end
    result = ArrayUtils.insert(array.length, array, valuesToInsert);
    assertEquals(new boolean[]{true, false, true, false, true}, result);

    // Test inserting into a null array
    result = ArrayUtils.insert(0, null, valuesToInsert);
    assertNull(result);

    // Test inserting null values into a non-null array
    result = ArrayUtils.insert(1, array, (boolean[]) null);
    assertEquals(array, result);

    // Test inserting into an empty array
    array = new boolean[0];
    result = ArrayUtils.insert(0, array, valuesToInsert);
    assertEquals(valuesToInsert, result);

    // Test boundary conditions for index
    try {
        ArrayUtils.insert(-1, array, valuesToInsert);
        fail("Expected IndexOutOfBoundsException");
    } catch (IndexOutOfBoundsException e) {
        assertTrue(true); // Expected exception
    }

    try {
        ArrayUtils.insert(array.length + 1, array, valuesToInsert);
        fail("Expected IndexOutOfBoundsException");
    } catch (IndexOutOfBoundsException e) {
        assertTrue(true); // Expected exception
    }
}
}
