@Test
public void test_critic_round_1() {
    assertEquals(3, ClassUtils.toClass(new Object[] { "string", 123, new ArrayList<>() }).length);
    assertArrayEquals(new Class<?>[] { null, null }, ClassUtils.toClass(new Object[] { null, null }));
    assertTrue(Arrays.equals(new Class<?>[] { String.class, Integer.class, ArrayList.class }, ClassUtils.toClass(new Object[] { "string", 123, new ArrayList<>() })));
}