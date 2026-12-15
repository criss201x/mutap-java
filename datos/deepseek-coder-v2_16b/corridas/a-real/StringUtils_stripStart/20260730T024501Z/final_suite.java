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

public class StringUtilsMutapTest {
    @Test
    public void test_condition_a() {
        Assert.assertNull(StringUtils.stripStart(null, null));
    }

    @Test
    public void testStripStartWithEmptyString() {
        Assert.assertEquals("", StringUtils.stripStart("", ""));
    }

    @Test
    public void testStripStartNoStrippingNeeded() {
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    }

    @Test
    public void testStripStartWithNullStripChars() {
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    }

    @Test
    public void testStripStartWhitespaceOnly() {
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
    }

    @Test
    public void testStripStartMultipleSpaces() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
    }

    @Test
    public void testStripStartSingleSpace() {
        Assert.assertEquals("abc ", StringUtils.stripStart(" abc ", null));
    }

    @Test
    public void testStripStartSpecificChars() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
    }
}
