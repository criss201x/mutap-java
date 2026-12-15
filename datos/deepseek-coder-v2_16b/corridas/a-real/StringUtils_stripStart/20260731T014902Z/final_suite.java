package org.apache.commons.lang3;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Assert;
import org.junit.Test;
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

public class StringUtilsMutapTest {
    @Test
public void test_condition_a_1() {
Assert.assertNull(StringUtils.stripStart(null, null));
}

@Test
public void test_condition_a_2() {
Assert.assertEquals("", StringUtils.stripStart("", ""));
}

@Test
public void test_condition_a_3() {
Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
}

@Test
public void test_condition_a_4() {
Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
}

@Test
public void test_condition_a_5() {
Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", ""));
}

@Test
public void test_condition_a_6() {
Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "y"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "x"));
}
}
