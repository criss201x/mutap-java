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
        String set = "k-p";
        Assert.assertEquals("helo", CharSetUtils.squeeze(str, set));
    }

    @Test
    public void testSqueezeNoChange() {
        String str = "hello";
        String set = "a-e";
        Assert.assertEquals(str, CharSetUtils.squeeze(str, set));
    }
}
```