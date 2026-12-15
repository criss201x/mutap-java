```java
@Test
public void testDecodeUrl() throws DecoderException {
    // Test case with no encoding
    byte[] input1 = "hello world".getBytes();
    byte[] expectedOutput1 = "hello world".getBytes();
    assertEquals(expectedOutput1, URLCodec.decodeUrl(input1));

    // Test case with plus sign encoding
    byte[] input2 = "hello+world".getBytes();
    byte[] expectedOutput2 = "hello world".getBytes();
    assertEquals(expectedOutput2, URLCodec.decodeUrl(input2));

    // Test case with hex encoding
    byte[] input3 = "hello%20world".getBytes();
    byte[] expectedOutput3 = "hello world".getBytes();
    assertEquals(expectedOutput3, URLCodec.decodeUrl(input3));

    // Test case with mixed encoding
    byte[] input4 = "hello+wo%72ld".getBytes();
    byte[] expectedOutput4 = "hello woorld".getBytes();
    assertEquals(expectedOutput4, URLCodec.decodeUrl(input4));

    // Test case with null input
    assertNull(URLCodec.decodeUrl(null));
}
```