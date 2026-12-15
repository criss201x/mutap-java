@Test
public void test_critic_round_1() {
    assertFalse(Base64.isBase64((byte) 127)); // Byte values within DECODE_TABLE range but not valid base64 characters;
    assertFalse(Base64.isBase64((byte) (DECODE_TABLE.length - 1))); // Edge case: byte value just below DECODE_TABLE length;
    assertTrue(Base64.isBase64(Base64.PAD_DEFAULT)); // PAD_DEFAULT is a valid base64 character (padding);
}