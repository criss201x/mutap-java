@Test
public void test_condition_a() {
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