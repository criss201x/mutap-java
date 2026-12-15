```java
@Test
public void test_mutated_version_detection() {
    // Test with positive numerator and zero denominator
    try {
        Fraction.getReducedFraction(5, 0);
        fail("Expected ArithmeticException for zero denominator");
    } catch (ArithmeticException e) {
        assertEquals("The denominator must not be zero", e.getMessage());
    }
    
    // Test with zero numerator in the mutated version
    try {
        Fraction.getReducedFraction(0, 5);
        fail("Expected different behavior due to mutation");
    } catch (ArithmeticException e) {
        assertEquals("overflow: can't negate", e.getMessage());
    }
}
```