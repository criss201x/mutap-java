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

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());
}


@Test
public void test_round_1() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpace.getOptions().size());

    // Check option 'a'
    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired());
    assertNull(optionAWithSpace.getType());

    // Check option 'b'
    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}


@Test
public void test_round_2() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpace.getOptions().size());

    // Check option 'a'
    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired()); // This should be false in the original method and true in the mutated method
    assertNull(optionAWithSpace.getType());

    // Check option 'b'
    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}


@Test
public void test_round_3() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpecialChar = "a!b";
    Options optionsWithSpecialChar = PatternOptionBuilder.parsePattern(patternWithSpecialChar);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpecialChar.getOptions().size());

    // Check option 'a'
    Option optionAWithSpecialChar = optionsWithSpecialChar.getOption("a");
    assertNotNull(optionAWithSpecialChar);
    assertTrue(optionAWithSpecialChar.isRequired()); // This should be false in the original method and true in the mutated method
    assertNull(optionAWithSpecialChar.getType());

    // Check option 'b'
    Option optionBWithSpecialChar = optionsWithSpecialChar.getOption("b");
    assertNotNull(optionBWithSpecialChar);
    assertFalse(optionBWithSpecialChar.isRequired());
    assertNull(optionBWithSpecialChar.getType());
}


@Test
public void test_round_4() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpecialChar = "a!b";
    Options optionsWithSpecialChar = PatternOptionBuilder.parsePattern(patternWithSpecialChar);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpecialChar.getOptions().size());

    // Check option 'a'
    Option optionAWithSpecialChar = optionsWithSpecialChar.getOption("a");
    assertNotNull(optionAWithSpecialChar);
    assertTrue(optionAWithSpecialChar.isRequired()); // This should be false in the original method and true in the mutated method
    assertNull(optionAWithSpecialChar.getType());

    // Check option 'b'
    Option optionBWithSpecialChar = optionsWithSpecialChar.getOption("b");
    assertNotNull(optionBWithSpecialChar);
    assertFalse(optionBWithSpecialChar.isRequired());
    assertNull(optionBWithSpecialChar.getType());
}


@Test
public void test_round_5() {
    String pattern = "ab!c";
    Options options = PatternOptionBuilder.parsePattern(pattern);

    // Check if the correct number of options are created
    assertEquals(3, options.getOptions().size());

    // Check option 'a'
    Option optionA = options.getOption("a");
    assertNotNull(optionA);
    assertFalse(optionA.isRequired());
    assertNull(optionA.getType());

    // Check option 'b'
    Option optionB = options.getOption("b");
    assertNotNull(optionB);
    assertTrue(optionB.isRequired());
    assertNull(optionB.getType());

    // Check option 'c'
    Option optionC = options.getOption("c");
    assertNotNull(optionC);
    assertFalse(optionC.isRequired());
    assertNull(optionC.getType());

    // Additional check to detect the mutation
    String patternWithSpace = " a!b";
    Options optionsWithSpace = PatternOptionBuilder.parsePattern(patternWithSpace);

    // Check if the correct number of options are created
    assertEquals(2, optionsWithSpace.getOptions().size());

    // Check option 'a'
    Option optionAWithSpace = optionsWithSpace.getOption("a");
    assertNotNull(optionAWithSpace);
    assertTrue(optionAWithSpace.isRequired()); // This should be false in both original and mutated method
    assertNull(optionAWithSpace.getType());

    // Check option 'b'
    Option optionBWithSpace = optionsWithSpace.getOption("b");
    assertNotNull(optionBWithSpace);
    assertFalse(optionBWithSpace.isRequired());
    assertNull(optionBWithSpace.getType());
}
}
