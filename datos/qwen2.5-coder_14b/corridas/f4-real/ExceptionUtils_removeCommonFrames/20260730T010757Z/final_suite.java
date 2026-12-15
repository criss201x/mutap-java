package org.apache.commons.lang3.exception;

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

public class ExceptionUtilsMutapTest {
    @Test
public void test_round_0() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);
}


@Test(expected = IllegalArgumentException.class)
public void test_round_1() {
    List<String> causeFrames = null;
    List<String> wrapperFrames = null;

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);
}

@Test
public void test_round_2() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);
}


@Test
public void test_round_3() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);
}
}
