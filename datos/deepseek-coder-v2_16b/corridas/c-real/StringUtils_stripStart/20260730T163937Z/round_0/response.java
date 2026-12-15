 ```java
import org.junit.Assert;
import org.junit.Test;

public class StringUtilsTest {
    @Test
    public void testStripStartWithNullString() {
        Assert.assertNull(StringUtils.stripStart(null, null));
    }

    @Test
    public void testStripStartWithEmptyString() {
        Assert.assertEquals("", StringUtils.stripStart("", ""));
    }

    @Test
    public void testStripStartNoStrippingNeeded() {
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    }

    @Test
    public void testStripStartWithNullStripChars() {
        Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("  abc", StringUtils.stripStart("  abc", null));
    }

    @Test
    public void testStripStartWhitespaceOnly() {
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", " "));
    }

    @Test
    public void testStripStartWithSpecificChars() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
        Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "y"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
    }
}
```