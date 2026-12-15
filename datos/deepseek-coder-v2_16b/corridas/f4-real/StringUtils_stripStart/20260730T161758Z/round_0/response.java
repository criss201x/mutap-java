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
    public void testStripStartWithoutStripChars() {
        Assert.assertEquals("abc", StringUtils.stripStart("abc", null));
        Assert.assertEquals("abc", StringUtils.stripStart("abc", ""));
        Assert.assertEquals("abc", StringUtils.stripStart("  abc", null));
    }

    @Test
    public void testStripStartWithWhitespaceStripChars() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("  abc", null));
        Assert.assertEquals("abc ", StringUtils.stripStart(" abc ", null));
    }

    @Test
    public void testStripStartWithSpecificStripChars() {
        Assert.assertEquals("abc  ", StringUtils.stripStart("yxabc  ", "xyz"));
        Assert.assertEquals("abc", StringUtils.stripStart("xabcy", "xyz"));
    }
}
```