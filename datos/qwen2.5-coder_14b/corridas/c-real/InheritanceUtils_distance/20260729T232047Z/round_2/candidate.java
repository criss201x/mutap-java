@Test
public void test_critic_round_2() {
    assertEquals(3, InheritanceUtils.distance(Integer.class, Comparable.class));
    assertEquals(1, InheritanceUtils.distance(Integer.class, int.class));
}