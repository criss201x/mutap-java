```java
@Test(expected = IllegalArgumentException.class)
public void test_mutated_version_null_check() {
    List<String> causeFrames = null;
    List<String> wrapperFrames = null;

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);
}
```