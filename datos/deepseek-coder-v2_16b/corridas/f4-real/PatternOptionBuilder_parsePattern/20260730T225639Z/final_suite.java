package org.apache.commons.cli;

import org.junit.Test;
import static org.junit.Assert.*;
import org.apache.commons.cli.Options;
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

public class PatternOptionBuilderMutapTest {
    @Test
    public void test_round_0() {
        // Test case 1: Simple pattern with one option
        String pattern1 = "f";
        Options options1 = PatternOptionBuilder.parsePattern(pattern1);
        Assert.assertEquals("Incorrect number of options", 1, options1.getOptions().size());
        Assert.assertTrue("Option 'f' should have no argument", !options1.getOption("f").hasArg());

        // Test case 2: Pattern with one option and an argument
        String pattern2 = "f:";
        Options options2 = PatternOptionBuilder.parsePattern(pattern2);
        Assert.assertEquals("Incorrect number of options", 1, options2.getOptions().size());
        Assert.assertTrue("Option 'f' should have an argument", options2.getOption("f").hasArg());

        // Test case 3: Pattern with multiple options and arguments
        String pattern3 = "f::a!";
        Options options3 = PatternOptionBuilder.parsePattern(pattern3);
        Assert.assertEquals("Incorrect number of options", 2, options3.getOptions().size());
        Assert.assertTrue("Option 'f' should have an argument", options3.getOption("f").hasArg());
        Assert.assertFalse("Option 'a' should not be required and have an argument", !options3.getOption("a").isRequired() && options3.getOption("a").hasArg());

        // Test case 4: Pattern with multiple options, arguments, and requirements
        String pattern4 = "f::a!b!";
        Options options4 = PatternOptionBuilder.parsePattern(pattern4);
        Assert.assertEquals("Incorrect number of options", 3, options4.getOptions().size());
        Assert.assertTrue("Option 'f' should have an argument", options4.getOption("f").hasArg());
        Assert.assertFalse("Option 'a' should not be required and have an argument", !options4.getOption("a").isRequired() && options4.getOption("a").hasArg());
        Assert.assertTrue("Option 'b' should be required and have no argument", options4.getOption("b").isRequired() && !options4.getOption("b").hasArg());
    }


@Test
public void test_round_1() {
    // Test case 1: Simple pattern with one option - should pass on original and fail on mutated version
    String pattern1 = "f";
    Options options1 = PatternOptionBuilder.parsePattern(pattern1);
    Assert.assertEquals("Incorrect number of options", 1, options1.getOptions().size());
    Assert.assertTrue("Option 'f' should have no argument", !options1.getOption("f").hasArg());

    // Test case 2: Pattern with one option and an argument - should pass on original and fail on mutated version
    String pattern2 = "f:";
    Options options2 = PatternOptionBuilder.parsePattern(pattern2);
    Assert.assertEquals("Incorrect number of options", 1, options2.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options2.getOption("f").hasArg());

    // Test case 3: Pattern with multiple options and arguments - should pass on original and fail on mutated version
    String pattern3 = "f::a!";
    Options options3 = PatternOptionBuilder.parsePattern(pattern3);
    Assert.assertEquals("Incorrect number of options", 2, options3.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options3.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options3.getOption("a").isRequired() && options3.getOption("a").hasArg());

    // Test case 4: Pattern with multiple options, arguments, and requirements - should pass on original and fail on mutated version
    String pattern4 = "f::a!b!";
    Options options4 = PatternOptionBuilder.parsePattern(pattern4);
    Assert.assertEquals("Incorrect number of options", 3, options4.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options4.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options4.getOption("a").isRequired() && options4.getOption("a").hasArg());
    Assert.assertTrue("Option 'b' should be required and have no argument", options4.getOption("b").isRequired() && !options4.getOption("b").hasArg());
}


@Test
public void test_round_2() {
    // Test case 1: Simple pattern with one option - should fail on mutated version and pass on original
    String pattern1 = "f";
    Options options1 = PatternOptionBuilder.parsePattern(pattern1);
    Assert.assertEquals("Incorrect number of options", 1, options1.getOptions().size());
    Assert.assertTrue("Option 'f' should have no argument", !options1.getOption("f").hasArg());

    // Test case 2: Pattern with one option and an argument - should fail on mutated version and pass on original
    String pattern2 = "f:";
    Options options2 = PatternOptionBuilder.parsePattern(pattern2);
    Assert.assertEquals("Incorrect number of options", 1, options2.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options2.getOption("f").hasArg());

    // Test case 3: Pattern with multiple options and arguments - should fail on mutated version and pass on original
    String pattern3 = "f::a!";
    Options options3 = PatternOptionBuilder.parsePattern(pattern3);
    Assert.assertEquals("Incorrect number of options", 2, options3.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options3.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options3.getOption("a").isRequired() && options3.getOption("a").hasArg());

    // Test case 4: Pattern with multiple options, arguments, and requirements - should fail on mutated version and pass on original
    String pattern4 = "f::a!b!";
    Options options4 = PatternOptionBuilder.parsePattern(pattern4);
    Assert.assertEquals("Incorrect number of options", 3, options4.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options4.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options4.getOption("a").isRequired() && options4.getOption("a").hasArg());
    Assert.assertTrue("Option 'b' should be required and have no argument", options4.getOption("b").isRequired() && !options4.getOption("b").hasArg());
}


@Test
public void test_round_3() {
    // Test case 1: Simple pattern with one option - should fail on mutated version and pass on original
    String pattern1 = "f";
    Options options1 = PatternOptionBuilder.parsePattern(pattern1);
    Assert.assertEquals("Incorrect number of options", 1, options1.getOptions().size());
    Assert.assertTrue("Option 'f' should have no argument", !options1.getOption("f").hasArg());

    // Test case 2: Pattern with one option and an argument - should fail on mutated version and pass on original
    String pattern2 = "f:";
    Options options2 = PatternOptionBuilder.parsePattern(pattern2);
    Assert.assertEquals("Incorrect number of options", 1, options2.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options2.getOption("f").hasArg());

    // Test case 3: Pattern with multiple options and arguments - should fail on mutated version and pass on original
    String pattern3 = "f::a!";
    Options options3 = PatternOptionBuilder.parsePattern(pattern3);
    Assert.assertEquals("Incorrect number of options", 2, options3.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options3.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options3.getOption("a").isRequired() && options3.getOption("a").hasArg());

    // Test case 4: Pattern with multiple options, arguments, and requirements - should fail on mutated version and pass on original
    String pattern4 = "f::a!b!";
    Options options4 = PatternOptionBuilder.parsePattern(pattern4);
    Assert.assertEquals("Incorrect number of options", 3, options4.getOptions().size());
    Assert.assertTrue("Option 'f' should have an argument", options4.getOption("f").hasArg());
    Assert.assertFalse("Option 'a' should not be required and have an argument", !options4.getOption("a").isRequired() && options4.getOption("a").hasArg());
    Assert.assertTrue("Option 'b' should be required and have no argument", options4.getOption("b").isRequired() && !options4.getOption("b").hasArg());
}
}
