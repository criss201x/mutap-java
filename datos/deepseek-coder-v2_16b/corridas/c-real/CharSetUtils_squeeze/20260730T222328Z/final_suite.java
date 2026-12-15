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
public void test_round_0() {
Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
Assert.assertNotNull(CharSetUtils.squeeze("hello", null));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}


@Test
public void test_critic_round_1() {
    assertEquals("", CharSetUtils.squeeze("", "k-p"));
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}


@Test
public void test_critic_round_2() {
    assertNull(CharSetUtils.squeeze(null, "k-p"));
}


@Test
public void test_critic_round_3() {
    assertEquals(null, CharSetUtils.squeeze(null, "k-p"));
    assertEquals("hello", CharSetUtils.squeeze("hello", null));
}
}
