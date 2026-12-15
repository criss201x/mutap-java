package org.apache.commons.cli;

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

public class PatternOptionBuilderMutapTest {
    @Test
public void test_round_0() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(3, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());
}


@Test
public void test_round_1() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(3, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional test to detect the change in the mutated version
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    assertEquals(2, optionsWithSpace.getOptions().size());

    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired());
    assertNull(optionAWithSpace.getType());

    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}


@Test
public void test_round_2() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(3, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional test to detect the change in the mutated version
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    assertEquals(2, optionsWithSpace.getOptions().size());

    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired()); // This should be false in the mutated version
    assertNull(optionAWithSpace.getType());

    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}


@Test
public void test_round_3() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(3, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional test to detect the change in the mutated version
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    assertEquals(2, optionsWithSpace.getOptions().size());

    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired()); // This should be true in the mutated version
    assertNull(optionAWithSpace.getType());

    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}


@Test
public void test_round_4() {
    String pattern = " a!b";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(2, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertTrue(optionA.isRequired()); // This should be false in the mutated version
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertFalse(optionB.isRequired());
    assertNull(optionB.getType());
}


@Test
public void test_round_5() {
    String pattern = " a!b";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    assertEquals(2, options.getOptions().size());

    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertTrue(optionA.isRequired()); // This should be false in the mutated version
    assertNull(optionA.getType());

    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertFalse(optionB.isRequired());
    assertNull(optionB.getType());
}
}
