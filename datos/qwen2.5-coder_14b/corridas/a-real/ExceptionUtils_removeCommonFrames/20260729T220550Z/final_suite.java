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
public void test_condition_a() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3",
        "Frame2"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1"), causeFrames);
}
}
