```java
@Test
public void test_insert_with_negative_index() {
    boolean[] originalArray = {true, false, true};
    boolean[] valuesToInsert = {false, true};

    try {
        ArrayUtils.insert(-1, originalArray, valuesToInsert);
        fail("Expected IndexOutOfBoundsException for negative index");
    } catch (IndexOutOfBoundsException e) {
        assertEquals("Exception message should match expected", "Index: -1, Length: 3", e.getMessage());
    }
}
```