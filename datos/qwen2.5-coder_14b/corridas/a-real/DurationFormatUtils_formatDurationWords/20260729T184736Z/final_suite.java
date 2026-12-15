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
public void test_condition_a() {
    // Test with no suppression and zero values
    assertEquals("0 days 0 hours 0 minutes 0 seconds", DurationFormatUtils.formatDurationWords(0, false, false));

    // Test with leading zeros suppressed
    assertEquals("1 hour 2 minutes 3 seconds", DurationFormatUtils.formatDurationWords(3723000, true, false));
    assertEquals("1 day 1 hour 1 minute 1 second", DurationFormatUtils.formatDurationWords(90061000, true, false));

    // Test with trailing zeros suppressed
    assertEquals("1 day 1 hour 1 minute", DurationFormatUtils.formatDurationWords(90061000, false, true));
    assertEquals("2 hours 3 minutes", DurationFormatUtils.formatDurationWords(7830000, false, true));

    // Test with both leading and trailing zeros suppressed
    assertEquals("1 hour 2 minutes", DurationFormatUtils.formatDurationWords(3723000, true, true));
    assertEquals("1 day 1 minute", DurationFormatUtils.formatDurationWords(90061000, true, true));

    // Test with negative durationMillis
    try {
        DurationFormatUtils.formatDurationWords(-1000, false, false);
        fail("Expected IllegalArgumentException for negative durationMillis");
    } catch (IllegalArgumentException e) {
        assertEquals("durationMillis must be positive", e.getMessage());
    }

    // Test with only one non-zero element
    assertEquals("1 day", DurationFormatUtils.formatDurationWords(86400000, false, false));
    assertEquals("1 hour", DurationFormatUtils.formatDurationWords(3600000, false, false));
    assertEquals("1 minute", DurationFormatUtils.formatDurationWords(60000, false, false));
    assertEquals("1 second", DurationFormatUtils.formatDurationWords(1000, false, false));

    // Test with pluralization
    assertEquals("2 days 3 hours 4 minutes 5 seconds", DurationFormatUtils.formatDurationWords(189845000, false, false));
}
}
