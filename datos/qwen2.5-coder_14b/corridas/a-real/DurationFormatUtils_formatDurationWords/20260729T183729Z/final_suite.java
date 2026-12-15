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
    assertEquals("1 day 2 hours 3 minutes 4 seconds", DurationFormatUtils.formatDurationWords(93724000, true, false));
    assertEquals("2 hours 3 minutes 4 seconds", DurationFormatUtils.formatDurationWords(8284000, true, false));

    // Test with trailing zeros suppressed
    assertEquals("1 day 2 hours 3 minutes", DurationFormatUtils.formatDurationWords(93723000, false, true));
    assertEquals("2 hours 3 minutes", DurationFormatUtils.formatDurationWords(8283000, false, true));

    // Test with both leading and trailing zeros suppressed
    assertEquals("1 day 2 hours 3 minutes", DurationFormatUtils.formatDurationWords(93723000, true, true));
    assertEquals("2 hours 3 minutes", DurationFormatUtils.formatDurationWords(8283000, true, true));

    // Test with negative duration
    try {
        DurationFormatUtils.formatDurationWords(-1, false, false);
        fail("Expected IllegalArgumentException for negative duration");
    } catch (IllegalArgumentException e) {
        assertEquals("durationMillis must be positive", e.getMessage());
    }

    // Test with pluralization
    assertEquals("1 day 1 hour 1 minute 1 second", DurationFormatUtils.formatDurationWords(90061000, false, false));
}
}
