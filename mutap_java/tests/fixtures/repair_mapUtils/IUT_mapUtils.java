@Test
public void controlTest() {
    assertEquals("{}", MapUtils.toString(new HashMap<String, String>()));
    assertEquals("", MapUtils.toString(null));
    Map<String, String> bad = new HashMap<String, String>();
    bad.put(null, "v");
}
