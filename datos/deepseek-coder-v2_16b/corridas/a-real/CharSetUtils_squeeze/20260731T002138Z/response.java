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
        String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, null));
    }

    @Test
    public void testSqueezeEmptySet() {
        String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, ""));
    }

    @Test
    public void testSqueezeValidInput() {
        String str = "hello";
        Assert.assertEquals("helo", CharSetUtils.squeeze(str, "k-p"));
    }

    @Test
    public void testSqueezeNoChangeNeeded() {
        String str = "hello";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, "a-e"));
    }
}
```