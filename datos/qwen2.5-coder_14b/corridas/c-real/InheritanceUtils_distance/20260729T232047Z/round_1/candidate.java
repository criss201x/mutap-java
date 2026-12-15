@Test
public void test_critic_round_1() {
    assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));
    assertEquals(0, InheritanceUtils.distance(int.class, int.class));
    assertEquals(2, InheritanceUtils.distance(Integer.class, Serializable.class));
}