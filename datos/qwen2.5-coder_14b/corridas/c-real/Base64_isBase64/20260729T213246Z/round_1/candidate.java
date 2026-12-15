@Test
public void test_critic_round_1() {
    assertFalse(Base64.isBase64((byte) 95)); // '_' is not a valid base64 character;
    assertFalse(Base64.isBase64((byte) (DECODE_TABLE.length - 1))); // Boundary case: last valid index in DECODE_TABLE;
    assertTrue(Base64.isBase64(Base64.PAD_DEFAULT)); // PAD_DEFAULT is a valid base64 character (padding);
}