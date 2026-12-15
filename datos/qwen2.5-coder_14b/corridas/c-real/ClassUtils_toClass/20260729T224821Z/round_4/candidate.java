@Test
public void test_critic_round_4() {
    assertArrayEquals(new Class<?>[] { Integer.class }, ClassUtils.toClass(new Object[] { 123 }));
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass(new Object[0]));
}