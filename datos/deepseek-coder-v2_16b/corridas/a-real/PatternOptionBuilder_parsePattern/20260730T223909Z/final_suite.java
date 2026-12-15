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
    public void test_condition_a() {
        // Test case 1: Simple pattern with one option
        String pattern1 = "f";
        Options options1 = PatternOptionBuilder.parsePattern(pattern1);
        Assert.assertEquals("Expected one option but got different number of options", 1, options1.getOptions().size());
        Assert.assertTrue("Option 'f' should have no argument", !options1.getOption("f").hasArg());

        // Test case 2: Pattern with one option and an argument
        String pattern2 = "f:";
        Options options2 = PatternOptionBuilder.parsePattern(pattern2);
        Assert.assertEquals("Expected two options but got different number of options", 1, options2.getOptions().size());
        Assert.assertTrue("Option 'f' should have an argument", options2.getOption("f").hasArg());

        // Test case 3: Pattern with one required option and an argument
        String pattern3 = "f!:";
        Options options3 = PatternOptionBuilder.parsePattern(pattern3);
        Assert.assertEquals("Expected two options but got different number of options", 1, options3.getOptions().size());
        Assert.assertTrue("Option 'f' should have an argument and be required", options3.getOption("f").hasArg() && options3.getOption("f").isRequired());

        // Test case 4: Pattern with multiple options
        String pattern4 = "f::g!";
        Options options4 = PatternOptionBuilder.parsePattern(pattern4);
        Assert.assertEquals("Expected three options but got different number of options", 3, options4.getOptions().size());
        Assert.assertTrue("Option 'f' should have no argument", !options4.getOption("f").hasArg());
        Assert.assertTrue("Option 'g' should have an argument and be required", options4.getOption("g").hasArg() && options4.getOption("g").isRequired());
    }
}
