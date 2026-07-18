@Test
public void testIsNumber() {
    assertTrue(Strings.isNumber("123"));
    assertTrue(Strings.isNumber("-4.5"));
    assertFalse(Strings.isNumber("12.3.4"));
    assertFalse(Strings.isNumber(""));
    assertFalse(Strings.isNumber(null));
}
