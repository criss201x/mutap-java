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
    public void testToLocale_InvalidLanguageCode() {
        LocaleUtils.toLocale("En_GB");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_InvalidCountryCode() {
        LocaleUtils.toLocale("en_Gb");
    }

    @Test(expected = IllegalArgumentException.class)
    public void testToLocale_TooShortWithSeparator() {
        LocaleUtils.toLocale("en_G");
    }

    @Test
    public void testToLocale_JustLanguageAndCountry() {
        Locale locale = LocaleUtils.toLocale("en_GB");
        Assert.assertEquals("Expected language 'en' and country 'GB'", "en", locale.getLanguage());
        Assert.assertEquals("Expected language 'en' and country 'GB'", "GB", locale.getCountry());
    }

    @Test
    public void testToLocale_FullFormat() {
        Locale locale = LocaleUtils.toLocale("en_GB_xxx");
        Assert.assertEquals("Expected language 'en', country 'GB' and variant 'xxx'", "en", locale.getLanguage());
        Assert.assertEquals("Expected language 'en', country 'GB' and variant 'xxx'", "GB", locale.getCountry());
        Assert.assertEquals("Expected language 'en', country 'GB' and variant 'xxx'", "xxx", locale.getVariant());
    }
}
```