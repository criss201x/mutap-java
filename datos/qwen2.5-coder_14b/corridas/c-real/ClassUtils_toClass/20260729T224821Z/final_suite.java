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

public class ClassUtilsMutapTest {
    @Test
public void test_round_0() {
    // Test with null input
    assertNull(ClassUtils.toClass((Object[]) null));

    // Test with empty array
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass());

    // Test with non-null elements
    Object[] objects = { "string", 123, new ArrayList<>() };
    Class<?>[] expectedClasses = { String.class, Integer.class, ArrayList.class };
    assertArrayEquals(expectedClasses, ClassUtils.toClass(objects));

    // Test with null elements
    objects = new Object[] { null, "string", null };
    expectedClasses = new Class<?>[] { null, String.class, null };
    assertArrayEquals(expectedClasses, ClassUtils.toClass(objects));
}


@Test
public void test_critic_round_1() {
    assertEquals(3, ClassUtils.toClass(new Object[] { "string", 123, new ArrayList<>() }).length);
    assertArrayEquals(new Class<?>[] { null, null }, ClassUtils.toClass(new Object[] { null, null }));
    assertTrue(Arrays.equals(new Class<?>[] { String.class, Integer.class, ArrayList.class }, ClassUtils.toClass(new Object[] { "string", 123, new ArrayList<>() })));
}


@Test
public void test_critic_round_2() {
    assertArrayEquals(new Class<?>[] { String.class }, ClassUtils.toClass(new Object[] { "string" }));
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass());
}


@Test
public void test_critic_round_3() {
    assertArrayEquals(new Class<?>[] { null }, ClassUtils.toClass(new Object[] { null }));
}


@Test
public void test_critic_round_4() {
    assertArrayEquals(new Class<?>[] { Integer.class }, ClassUtils.toClass(new Object[] { 123 }));
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass(new Object[0]));
}
}
