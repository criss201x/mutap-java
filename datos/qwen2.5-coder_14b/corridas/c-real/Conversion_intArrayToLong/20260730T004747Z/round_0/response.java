```java
@Test
public void testIntArrayToLong() {
    // Test with an empty source array and no integers to convert
    assertEquals(0L, Conversion.intArrayToLong(new int[0], 0, 0L, 0, 0));

    // Test with a single integer that fits within the destination long
    assertEquals(123456789L, Conversion.intArrayToLong(new int[]{123456789}, 0, 0L, 0, 1));

    // Test with multiple integers and different positions
    int[] src = {0x12345678, 0x9abcdef0};
    assertEquals(0x123456789abcdef0L, Conversion.intArrayToLong(src, 0, 0L, 0, 2));

    // Test with a partial integer at the end of the destination long
    assertEquals(0x12345678L, Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0L, 0, 1));
    assertEquals(0x1234567800000000L, Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0L, 32, 1));

    // Test with an initial value in the destination long
    assertEquals(0x9abcdef012345678L, Conversion.intArrayToLong(src, 0, 0x9abcdef0L, 0, 2));
    assertEquals(0x9abcdef012345678L, Conversion.intArrayToLong(src, 0, 0x9abcdef0L, 32, 2));

    // Test with a single integer that partially overlaps the destination long
    assertEquals(0x12345678abcdef0L, Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0xabcdef0L, 32, 1));

    // Test with an exception for too many integers to convert
    try {
        Conversion.intArrayToLong(new int[0], 0, 0L, 0, 3);
        fail("Expected IllegalArgumentException");
    } catch (IllegalArgumentException e) {
        assertEquals("(nInts-1)*32+dstPos is greater or equal to than 64", e.getMessage());
    }

    // Test with an exception for null source array
    try {
        Conversion.intArrayToLong(null, 0, 0L, 0, 1);
        fail("Expected NullPointerException");
    } catch (NullPointerException e) {
        // Expected exception
    }

    // Test with an exception for out-of-bounds source position
    try {
        Conversion.intArrayToLong(new int[]{1}, 1, 0L, 0, 1);
        fail("Expected ArrayIndexOutOfBoundsException");
    } catch (ArrayIndexOutOfBoundsException e) {
        // Expected exception
    }
}
```