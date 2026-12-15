 ```java
import org.junit.Assert;
import org.junit.Test;

public class CharSetUtilsTest {
    @Test
    public void testSqueezeNullStr() {
        Assert.assertNull(CharSetUtils.squeeze(null, "k-p"));
    }

    @Test
    public void testSqueezeEmptyStr() {
        Assert.assertEquals("", CharSetUtils.squeeze("", "k-p"));
    }

    @Test
    public void testSqueezeNullSet() {
        Assert.assertNotNull(CharSetUtils.squeeze("hello", null));
    }

    @Test
    public void testSqueezeEmptySet() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    }

    @Test
    public void testSqueezeBasicCase() {
        Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    }

    @Test
    public void testSqueezeNoChangeNeeded() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
    }
}
```