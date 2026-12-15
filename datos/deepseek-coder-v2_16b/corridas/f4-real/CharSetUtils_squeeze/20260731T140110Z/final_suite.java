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
public void test_round_1() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // Additional test case to detect the fault:
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p")); // This should fail on the mutated version
}


@Test
public void test_round_2() {
    Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    // Additional test case to detect the fault:
    Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p")); // This should fail on the mutated version
    // Test case for the mutated method where 'ch < inChars' is changed to 'ch == lastChar'
 // This should pass on the original method but fail on the mutated one}
}
