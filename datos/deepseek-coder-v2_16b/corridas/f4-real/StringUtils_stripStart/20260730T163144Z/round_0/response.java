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
        Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
    }

    @Test
    public void testStripStartWithWhitespace() {
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", ""));
    }

    @Test
    public void testStripStartWithMultipleWhitespaces() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", null));
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc  ", ""));
    }

    @Test
    public void testStripStartWithCharactersToRemove() {
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "xyz"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "y"));
        Assert.assertEquals("abc", StringUtils.stripStart("yxabc", "x"));
    }
}
```