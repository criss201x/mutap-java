package org.apache.commons.cli;

import org.junit.Test;
import static org.junit.Assert.*;
import org.apache.commons.cli.Options;
import org.junit.Assert;
import static org.junit.Assert.*;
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
    public void test_condition_a_1() {
        // Test case 1: Simple pattern with one option
        String pattern1 = "f";
        Options options1 = PatternOptionBuilder.parsePattern(pattern1);
        assertEquals("Expected one option with name 'f' and no argument", 1, options1.getOptions().size());
        assertTrue("Option should not be required", !options1.getOption("f").isRequired());
        assertNull("Argument type should be null", options1.getOption("f").getType());

        // Test case 2: Pattern with one option and argument
        String pattern2 = "f::";
        Options options2 = PatternOptionBuilder.parsePattern(pattern2);
        assertEquals("Expected one option with name 'f' and with an argument", 1, options2.getOptions().size());
        assertTrue("Option should not be required", !options2.getOption("f").isRequired());
        assertNotNull("Argument type should not be null", options2.getOption("f").getType());

        // Test case 3: Pattern with multiple options and requirements
        String pattern3 = "f::!a";
        Options options3 = PatternOptionBuilder.parsePattern(pattern3);
        assertEquals("Expected two options, 'f' and 'a'", 2, options3.getOptions().size());
        assertTrue("Option 'f' should not be required", !options3.getOption("f").isRequired());
        assertNotNull("Option 'f' argument type should not be null", options3.getOption("f").getType());
        assertTrue("Option 'a' should be required", options3.getOption("a").isRequired());
        assertNull("Option 'a' argument type should be null", options3.getOption("a").getType());
    }
}
