package org.apache.commons.lang3.reflect;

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

public class InheritanceUtilsMutapTest {
    @Test
public void test_round_0() {
    assertEquals(0, InheritanceUtils.distance(String.class, String.class));
    assertEquals(-1, InheritanceUtils.distance(null, String.class));
    assertEquals(-1, InheritanceUtils.distance(String.class, null));
    assertEquals(-1, InheritanceUtils.distance(String.class, Integer.class));
    assertEquals(1, InheritanceUtils.distance(Integer.class, Number.class));
    assertEquals(2, InheritanceUtils.distance(Integer.class, Object.class));
}


@Test
public void test_critic_round_1() {
    assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));
    assertEquals(0, InheritanceUtils.distance(int.class, int.class));
    assertEquals(3, InheritanceUtils.distance(ArrayList.class, Object.class));
}


@Test
public void test_critic_round_2() {
    assertEquals(-1, InheritanceUtils.distance(Integer.class, Integer.TYPE));
}


@Test
public void test_critic_round_3() {
    assertEquals(-1, InheritanceUtils.distance(Integer.TYPE, Integer.class));
    assertEquals(-1, InheritanceUtils.distance(null, null));
}


@Test
public void test_critic_round_4() {
    assertEquals(-1, InheritanceUtils.distance(ArrayList.class, Collection.class));
    assertTrue(InheritanceUtils.distance(String.class, Runnable.class) == -1 && InheritanceUtils.distance(null, String.class) == -1);
}
}
