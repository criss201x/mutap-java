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
public void test_round_0() {
Assert.assertNull(StringUtils.stripStart(null, null));
Assert.assertEquals("", StringUtils.stripStart("", ""));
Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", " "));
Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
}


@Test
public void test_critic_round_1() {
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
    assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
    assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}


@Test
public void test_critic_round_2() {
    assertEquals("null", StringUtils.stripStart(null, null));
}


@Test
public void test_critic_round_3() {
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    assertEquals("", StringUtils.stripStart("", ""));
Assert.assertNull(StringUtils.stripStart(null, null));
    assertEquals("abc", StringUtils.stripStart("  abc", " "));
assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
}
}
