package com.zappos.json.util;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.Test;
import com.zappos.json.util.Strings;

public class StringsMutapTest {
    @Test
public void test_round_0() {
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("-4.5"));
    assertFalse(Strings.isNumber("12.3.4"));
    assertFalse(Strings.isNumber(""));
    assertFalse(Strings.isNumber(null));
}


@Test public void test_round_1() { assertTrue(Strings.isNumber("7")); }


@Test public void test_round_2() { assertFalse(Strings.isNumber(".5")); }


@Test public void test_round_3() { assertFalse(Strings.isNumber("+123")); }


@Test public void test_round_4() { assertTrue(Strings.isNumber("7")); }


@Test public void test_round_5() { assertFalse(Strings.isNumber("1-2")); }


@Test public void test_round_6() { assertFalse(Strings.isNumber("1a2")); }


@Test public void test_round_7() { assertTrue(Strings.isNumber("7")); }
}
