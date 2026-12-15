```java
@Test
public void test_mutated_version_detection() {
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
```