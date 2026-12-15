 ```java
import org.junit.Assert;
import org.junit.Test;
import java.util.Locale;

public class LocaleUtilsTest {
    @Test
    public void testToLocale_NullInput() {
        Assert.assertNull("toLocale should return null for null input", LocaleUtils.toLocale(null));
    }

    @Test
    public void testToLocale_EmptyString() {
        Locale expected = new Locale("", "");
        Assert.assertEquals("toLocale should return a Locale with empty language and country", expected, LocaleUtils.toLocale(""));
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidFormatWithHash() {
        LocaleUtils.toLocale("en_GB#");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_TooShortWithoutSeparator() {
        LocaleUtils.toLocale("en001");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidLanguageCode() {
        LocaleUtils.toLocale("En_GB");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidCountryCode() {
        LocaleUtils.toLocale("en_Gb");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_TooShortWithSeparator() {
        LocaleUtils.toLocale("en_GB_xxx_extra");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidSeparator() {
        LocaleUtils.toLocale("en-GB_xxx");
    }

    @Test
    public void testToLocale_ValidFormatWithoutVariant() {
        Locale expected = new Locale("en", "GB");
        Assert.assertEquals("toLocale should return the correct Locale for valid format without variant", expected, LocaleUtils.toLocale("en_GB"));
    }

    @Test
    public void testToLocale_ValidFormatWithVariant() {
        Locale expected = new Locale("en", "GB", "xxx");
        Assert.assertEquals("toLocale should return the correct Locale for valid format with variant", expected, LocaleUtils.toLocale("en_GB_xxx"));
    }
}
```