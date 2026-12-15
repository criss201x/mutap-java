```java
@Test
public void testDecodeQuotedPrintable() throws DecoderException {
    // Test case: simple quoted-printable encoded string
    byte[] input = "=48=65=6C=6C=6F".getBytes(); // "Hello" in quoted-printable
    byte[] expectedOutput = "Hello".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: string with no encoding
    input = "Hello World".getBytes();
    expectedOutput = "Hello World".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: string with soft line break
    input = "=48=65=6C=\r\n=6C=6F".getBytes(); // "Hello" split by soft line break
    expectedOutput = "Hello".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: empty input
    input = new byte[0];
    expectedOutput = new byte[0];
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: null input
    assertNull(QuotedPrintableCodec.decodeQuotedPrintable(null));
}
```