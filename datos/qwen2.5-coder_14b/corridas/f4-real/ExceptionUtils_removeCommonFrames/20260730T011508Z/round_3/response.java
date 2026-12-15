```java
@Test
public void test_round_3() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1", "Frame2"), causeFrames);
}
```