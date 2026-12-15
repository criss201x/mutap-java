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
        Locale locale = LocaleUtils.toLocale("");
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getLanguage());
        Assert.assertEquals("Expected empty string to result in new Locale('', '')", "", locale.getCountry());
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidFormatWithHash() {
        LocaleUtils.toLocale("en_GB#");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_TooShortWithoutSeparator() {
        LocaleUtils.toLocale("en");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_TooShortWithSeparator() {
        LocaleUtils.toLocale("en_");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidLanguageCode() {
        LocaleUtils.toLocale("EN_GB");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidCountryCode() {
        LocaleUtils.toLocale("en_gB");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidSeparator() {
        LocaleUtils.toLocale("en-GB");
    }

    @Test
    public void testToLocale_ValidShortFormat() {
        Locale locale = LocaleUtils.toLocale("en");
        Assert.assertEquals("Expected valid short format to result in new Locale('en', '')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid short format to result in new Locale('en', '')", "", locale.getCountry());
    }

    @Test
    public void testToLocale_ValidLongFormat() {
        Locale locale = LocaleUtils.toLocale("en_GB");
        Assert.assertEquals("Expected valid long format to result in new Locale('en', 'GB')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid long format to result in new Locale('en', 'GB')", "GB", locale.getCountry());
    }

    @Test
    public void testToLocale_ValidLongFormatWithVariant() {
        Locale locale = LocaleUtils.toLocale("en_GB_xxx");
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "en", locale.getLanguage());
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "GB", locale.getCountry());
        Assert.assertEquals("Expected valid long format with variant to result in new Locale('en', 'GB', 'xxx')", "xxx", locale.getVariant());
    }
}
```