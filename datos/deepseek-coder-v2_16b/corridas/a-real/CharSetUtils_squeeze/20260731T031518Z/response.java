 ```java
import org.junit.Assert;
import org.junit.Test;
import org.apache.commons.lang3.CharSetUtils;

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
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", null));
    }

    @Test
    public void testSqueezeEmptySet() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", ""));
    }

    @Test
    public void testSqueezeWithRepetitions() {
        Assert.assertEquals("helo", CharSetUtils.squeeze("hello", "k-p"));
    }

    @Test
    public void testSqueezeWithoutRepetitions() {
        Assert.assertEquals("hello", CharSetUtils.squeeze("hello", "a-e"));
    }
}
```