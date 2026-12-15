@Test
public void test_critic_round_2() {
    assertArrayEquals(new Class<?>[] { null }, ClassUtils.toClass(new Object[] { null }));
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass());
}