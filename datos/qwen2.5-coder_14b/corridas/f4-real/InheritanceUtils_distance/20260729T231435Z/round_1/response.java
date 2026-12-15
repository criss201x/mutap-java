```java
@Test
public void test_mutated_version_detection() {
    assertEquals(-1, InheritanceUtils.distance(Integer.class, Object.class));
}
```