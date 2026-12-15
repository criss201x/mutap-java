package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Assert;
import org.junit.Test;
import org.apache.commons.lang3.CharSetUtils;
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

public class CharSetUtilsMutapTest {
    @Test
public void test_condition_a_1() {
Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
}

@Test
public void test_condition_a_2() {
Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
}

@Test
public void test_condition_a_3() {
String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, null));
}

@Test
public void test_condition_a_4() {
String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, ""));
}

@Test
public void test_condition_a_5() {
String str = "hello";
        String set = "k-p";
        Assert.assertEquals("helo", CharSetUtils.squeeze(str, set));
}

@Test
public void test_condition_a_6() {
String str = "hello";
        String set = "a-e";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, set));
}
}
