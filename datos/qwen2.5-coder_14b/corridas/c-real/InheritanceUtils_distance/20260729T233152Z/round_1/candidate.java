@Test
public void test_critic_round_1() {
    assertEquals(-1, InheritanceUtils.distance(String.class, Runnable.class));
    assertEquals(-1, InheritanceUtils.distance(int.class, Integer.class));
    assertEquals(-1, InheritanceUtils.distance(Integer.class, String.class));
}