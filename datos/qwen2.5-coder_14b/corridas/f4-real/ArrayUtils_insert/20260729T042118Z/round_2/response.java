```java
@Test
public void test_insert_at_zero_with_non_empty_values() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the beginning with non-empty values
    boolean[] result1 = ArrayUtils.insert(0, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result1.length);
    assertTrue("First element should be false", !result1[0]);
    assertTrue("Second element should be true", result1[1]);

    // Verify that the rest of the array is correctly shifted
    assertTrue("Third element should be true", result1[2]);
    assertTrue("Fourth element should be false", !result1[3]);
    assertTrue("Fifth element should be true", result1[4]);
}
```