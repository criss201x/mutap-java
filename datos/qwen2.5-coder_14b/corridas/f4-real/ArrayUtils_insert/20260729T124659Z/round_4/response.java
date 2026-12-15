```java
@Test
public void test_insert_at_end_with_non_empty_values() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    // Insert at the end with non-empty values
    boolean[] result1 = ArrayUtils.insert(3, originalArray, valuesToInsert);
    assertEquals("Result should have 5 elements", 5, result1.length);
    assertTrue("Fourth element should be false", !result1[3]);
    assertTrue("Fifth element should be true", result1[4]);

    // Verify that the rest of the array is correctly shifted
    assertTrue("First element should be true", result1[0]);
    assertTrue("Second element should be false", !result1[1]);
    assertTrue("Third element should be true", result1[2]);
}
```