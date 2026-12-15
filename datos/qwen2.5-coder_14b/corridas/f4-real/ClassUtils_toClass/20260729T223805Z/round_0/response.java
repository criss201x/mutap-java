```java
@Test
public void testToClass() {
    // Test with null input
    assertNull(ClassUtils.toClass((Object[]) null));

    // Test with empty array
    assertArrayEquals(ArrayUtils.EMPTY_CLASS_ARRAY, ClassUtils.toClass());

    // Test with non-null elements
    Object[] objects = { "string", 123, new ArrayList<>() };
    Class<?>[] expectedClasses = { String.class, Integer.class, ArrayList.class };
    assertArrayEquals(expectedClasses, ClassUtils.toClass(objects));

    // Test with null elements
    objects = new Object[] { null, "string", null };
    expectedClasses = new Class<?>[] { null, String.class, null };
    assertArrayEquals(expectedClasses, ClassUtils.toClass(objects));
}
```