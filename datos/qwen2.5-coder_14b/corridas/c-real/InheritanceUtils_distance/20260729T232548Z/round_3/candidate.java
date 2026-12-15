@Test
public void test_critic_round_3() {
    assertEquals(0, InheritanceUtils.distance(Integer.TYPE, Integer.class));
    assertEquals(-1, InheritanceUtils.distance(null, null));
}