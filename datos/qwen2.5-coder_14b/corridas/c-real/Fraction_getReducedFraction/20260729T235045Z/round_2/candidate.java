@Test
public void test_critic_round_2() {
    assertEquals(Fraction.getReducedFraction(1, 2), Fraction.getReducedFraction(-2, 4));
    try { Fraction.getReducedFraction(5, 0); fail("Expected ArithmeticException for zero denominator"); } catch (ArithmeticException e) { assertEquals("The denominator must not be zero", e.getMessage()); };
}