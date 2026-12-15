package org.apache.commons.lang3.math;

import org.junit.Test;
import static org.junit.Assert.*;
import org.apache.commons.lang3.math.Fraction;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.fail;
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

public class FractionMutapTest {
    @Test
public void test_round_0() {
    // Test with positive numbers
    assertEquals(Fraction.getReducedFraction(1, 2), Fraction.getReducedFraction(2, 4));
    
    // Test with negative numerator and denominator
    assertEquals(Fraction.getReducedFraction(-1, 2), Fraction.getReducedFraction(-2, 4));
    assertEquals(Fraction.getReducedFraction(1, -2), Fraction.getReducedFraction(2, -4));
    assertEquals(Fraction.getReducedFraction(-1, -2), Fraction.getReducedFraction(-2, -4));
    
    // Test with zero numerator
    assertEquals(Fraction.ZERO, Fraction.getReducedFraction(0, 5));
    assertEquals(Fraction.ZERO, Fraction.getReducedFraction(0, -5));
    
    // Test with negative denominator and special case of Integer.MIN_VALUE
    try {
        Fraction.getReducedFraction(Integer.MIN_VALUE, -2);
        fail("Expected ArithmeticException for overflow");
    } catch (ArithmeticException e) {
        assertEquals("overflow: can't negate", e.getMessage());
    }
    
    // Test with zero denominator
    try {
        Fraction.getReducedFraction(5, 0);
        fail("Expected ArithmeticException for zero denominator");
    } catch (ArithmeticException e) {
        assertEquals("The denominator must not be zero", e.getMessage());
    }
}


@Test
public void test_round_1() {
    // Test with zero numerator, which should return Fraction.ZERO in the original version
    assertEquals(Fraction.ZERO, Fraction.getReducedFraction(0, 5));
    
    // In the mutated version, this will incorrectly return a different fraction
    try {
        Fraction.getReducedFraction(0, 5);
        fail("Expected an unexpected result due to mutation");
    } catch (Exception e) {
        // The exact behavior may vary, but it should not be Fraction.ZERO
        assertNotEquals(Fraction.ZERO, Fraction.getReducedFraction(0, 5));
    }
}
}
