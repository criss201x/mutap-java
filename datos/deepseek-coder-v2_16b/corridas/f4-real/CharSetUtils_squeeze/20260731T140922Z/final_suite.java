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
        Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
        Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
        String str = "hello";
        Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
        str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, null));
        str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, ""));
    }


@Test
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}


@Test
public void test_round_2() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}


@Test
public void test_round_3() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}


@Test
public void test_round_4() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}


@Test
public void test_round_5() {
    Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    String str = "hello";
    Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    str = "hello";
    Assert.assertEquals("hello", CharSetUtils.squeeze(str, "a-e")); // This should fail on the mutated version because it expects "helo"
}
}
