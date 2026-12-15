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
public void test_condition_a() {
    assertEquals(0, InheritanceUtils.distance(String.class, String.class));
    assertEquals(-1, InheritanceUtils.distance(null, String.class));
    assertEquals(-1, InheritanceUtils.distance(String.class, null));
    assertEquals(-1, InheritanceUtils.distance(String.class, Integer.class));
    assertEquals(1, InheritanceUtils.distance(Integer.class, Number.class));
    assertEquals(2, InheritanceUtils.distance(Integer.class, Object.class));
}
}
