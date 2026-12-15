@Test
public void test_condition_a() {
    assertEquals(0, InheritanceUtils.distance(String.class, String.class));
    assertEquals(-1, InheritanceUtils.distance(null, String.class));
    assertEquals(-1, InheritanceUtils.distance(String.class, null));
    assertEquals(-1, InheritanceUtils.distance(String.class, Integer.class));
    assertEquals(1, InheritanceUtils.distance(Integer.class, Number.class));
    assertEquals(2, InheritanceUtils.distance(Integer.class, Object.class));
}