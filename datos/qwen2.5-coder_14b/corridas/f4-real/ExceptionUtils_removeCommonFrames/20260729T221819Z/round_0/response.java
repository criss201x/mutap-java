```java
@Test
public void testRemoveCommonFrames() {
    List<String> causeFrames = new ArrayList<>(Arrays.asList(
        "Frame1",
        "Frame2",
        "Frame3"
    ));
    List<String> wrapperFrames = new ArrayList<>(Arrays.asList(
        "Frame4",
        "Frame3",
        "Frame2"
    ));

    ExceptionUtils.removeCommonFrames(causeFrames, wrapperFrames);

    assertEquals(Arrays.asList("Frame1"), causeFrames);
}
```