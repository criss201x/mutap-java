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

public class CharSetUtilsMutapTest {
    @Test
public void test_round_0() {
Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
}


@Test
public void test_critic_round_1() {
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
}


@Test
public void test_critic_round_2() {
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}


@Test
public void test_critic_round_3() {
    assertNull(CharSetUtils.squeeze(null, "a-z"));
}
}
