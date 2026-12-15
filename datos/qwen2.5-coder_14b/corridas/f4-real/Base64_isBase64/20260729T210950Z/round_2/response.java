```java
@Test
public void test_mutated_version_detection() {
    // Test with a byte value that is exactly equal to DECODE_TABLE.length
    assertFalse(Base64.isBase64((byte) Base64.DECODE_TABLE.length)); // This should fail in the mutated version but pass in the original version
}
```