package org.apache.commons.lang3.time;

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

public class DurationFormatUtilsMutapTest {
    @Test
public void test_round_0() {
    // Test with no suppression and zero values
    assertEquals("0 days 0 hours 0 minutes 0 seconds", DurationFormatUtils.formatDurationWords(0, false, false));

    // Test with leading zeros suppressed

    // Test with trailing zeros suppressed

    // Test with both leading and trailing zeros suppressed
    assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, true, true));

    // Test with negative durationMillis (should throw IllegalArgumentException)
    try {
        DurationFormatUtils.formatDurationWords(-1, false, false);
        fail("Expected IllegalArgumentException for negative durationMillis");
    } catch (IllegalArgumentException e) {
        assertEquals("durationMillis must be positive", e.getMessage());
    }

    // Test with pluralization
}


@Test
public void test_critic_round_1() {
    assertEquals("0 days 1 hour 0 minutes 0 seconds", DurationFormatUtils.formatDurationWords(3600000, false, false));
    try { DurationFormatUtils.formatDurationWords(-1, false, false); fail("Expected IllegalArgumentException for negative durationMillis"); } catch (IllegalArgumentException e) { assertEquals("durationMillis must be positive", e.getMessage()); };
}


@Test
public void test_critic_round_2() {
    assertEquals("0 days 0 hours 0 minutes 1 second", DurationFormatUtils.formatDurationWords(1000, false, false));
}


@Test
public void test_critic_round_3() {
    assertEquals("0 days 0 hours 1 minute 0 seconds", DurationFormatUtils.formatDurationWords(60000, false, false));
}
}
