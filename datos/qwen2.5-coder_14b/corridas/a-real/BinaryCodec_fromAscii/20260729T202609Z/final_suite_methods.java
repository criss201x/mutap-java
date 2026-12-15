@Test
public void test_condition_a() {
    // Test with a simple binary string "1010" which should be converted to byte 10 (0b1010)
    char[] asciiInput = {'1', '0', '1', '0'};
    byte[] expectedOutput = {10};
    assertEquals("Test failed for input '1010'", expectedOutput, BinaryCodec.fromAscii(asciiInput));

    // Test with a binary string "1111" which should be converted to byte 15 (0b1111)
    asciiInput = new char[] {'1', '1', '1', '1'};
    expectedOutput = new byte[] {15};
    assertEquals("Test failed for input '1111'", expectedOutput, BinaryCodec.fromAscii(asciiInput));

    // Test with an empty array
    asciiInput = new char[0];
    expectedOutput = new byte[0]; // Assuming EMPTY_BYTE_ARRAY is not accessible, use a new empty byte array
    assertEquals("Test failed for empty input", expectedOutput, BinaryCodec.fromAscii(asciiInput));

    // Test with null input
    asciiInput = null;
    expectedOutput = new byte[0]; // Assuming EMPTY_BYTE_ARRAY is not accessible, use a new empty byte array
    assertEquals("Test failed for null input", expectedOutput, BinaryCodec.fromAscii(asciiInput));

    // Test with a binary string "10000000" which should be converted to byte 128 (0b10000000)
    asciiInput = new char[] {'1', '0', '0', '0', '0', '0', '0', '0'};
    expectedOutput = new byte[] {(byte) 128};
    assertEquals("Test failed for input '10000000'", expectedOutput, BinaryCodec.fromAscii(asciiInput));

    // Test with a binary string "00000000" which should be converted to byte 0 (0b00000000)
    asciiInput = new char[] {'0', '0', '0', '0', '0', '0', '0', '0'};
    expectedOutput = new byte[] {0};
    assertEquals("Test failed for input '00000000'", expectedOutput, BinaryCodec.fromAscii(asciiInput));
}