```java
@Test
public void test_insert_with_empty_values_array() {
    boolean[] originalArray = {true, false, true};
    boolean[] emptyValues = {};

    // Insert with an empty values array at various positions
    boolean[] result1 = ArrayUtils.insert(0, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result1);

    boolean[] result2 = ArrayUtils.insert(1, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result2);

    boolean[] result3 = ArrayUtils.insert(2, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result3);

    boolean[] result4 = ArrayUtils.insert(3, originalArray, emptyValues);
    assertArrayEquals("Result should be a clone of the original array", originalArray, result4);
}
```