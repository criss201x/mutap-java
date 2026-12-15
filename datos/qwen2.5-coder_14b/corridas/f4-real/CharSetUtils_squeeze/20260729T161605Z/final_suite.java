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

public class CharSetUtilsMutapTest {
    @Test
public void test_round_0() {
    // Test null input string
    assertNull(CharSetUtils.squeeze(null, "a-z"));
    
    // Test empty input string
    assertEquals("", CharSetUtils.squeeze("", "a-z"));
    
    // Test null set
    assertEquals("hello", CharSetUtils.squeeze("hello", (String[]) null));
    
    // Test empty set
    assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    
    // Test squeezing characters in the set
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    
    // Test no characters to squeeze
    assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
}


@Test
public void test_round_1() {
    // Test case to detect the mutation where 'ch < inChars' is used instead of 'ch == inChars'
    assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    
    // Mutated version should fail this test case
    assertNotEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
}
}
