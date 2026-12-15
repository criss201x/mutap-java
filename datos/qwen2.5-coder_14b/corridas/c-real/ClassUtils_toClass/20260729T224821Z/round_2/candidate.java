@Test
public void test_critic_round_2() {
    assertArrayEquals(new Class<?>[] { String.class }, ClassUtils.toClass(new Object[] { "string" }));
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass());
}