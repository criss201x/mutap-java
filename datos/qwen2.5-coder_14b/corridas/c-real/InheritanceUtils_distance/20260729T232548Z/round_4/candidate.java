@Test
public void test_critic_round_4() {
    assertEquals(3, InheritanceUtils.distance(ArrayList.class, Collection.class));
    assertTrue(InheritanceUtils.distance(String.class, Runnable.class) == -1 && InheritanceUtils.distance(null, String.class) == -1);
}