 ```java
import org.junit.Assert;
import org.junit.Test;

public class CharSetUtilsTest {
    @Test
    public void testSqueezeNullStr() {
        Assert.assertNull(CharSetUtils.squeeze(null, "a-z"));
    }

    @Test
    public void testSqueezeEmptyStr() {
        Assert.assertEquals("", CharSetUtils.squeeze("", "a-z"));
    }

    @Test
    public void testSqueezeNullSet() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    }

    @Test
    public void testSqueezeEmptySet() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    }

    @Test
    public void testSqueezeNoRepetitions() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-z"));
    }

    @Test
    public void testSqueezeWithRepetitions() {
        Assert.assertEquals("helo", CharSetUtils.squeeze("hellooo", "o"));
    }

    @Test
    public void testSqueezeWithMultipleSets() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-z"));
    }
}
```