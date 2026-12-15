package org.apache.commons.lang3.exception;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Test;
import static org.junit.Assert.assertEquals;
import java.util.Arrays;
import java.util.ArrayList;
import java.util.List;
import org.apache.commons.lang3.exception.ExceptionUtils;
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
}
