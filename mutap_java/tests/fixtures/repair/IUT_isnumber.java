@Test
public void controlTest() {
    assertTrue(Strings.isNumber("123"));
    assertFalse(Strings.isNumber("12.3.4"));
    assertEquals(false, Strings.isNumber("12.3.4"));
}
