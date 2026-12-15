@Test
public void test_critic_round_1() {
    assertEquals(Fraction.getReducedFraction(1, 2), Fraction.getReducedFraction(-2, -4));
    assertEquals(Fraction.ZERO, Fraction.getReducedFraction(Integer.MIN_VALUE, Integer.MIN_VALUE));
    try { Fraction.getReducedFraction(5, 0); fail("Expected ArithmeticException for zero denominator"); } catch (ArithmeticException e) { assertEquals("The denominator must not be zero", e.getMessage()); };
}