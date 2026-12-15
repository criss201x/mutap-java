```java
@Test
public void testToLocale() {
    // Test null input
    assertNull(LocaleUtils.toLocale(null));

    // Test empty string input
    assertEquals(new Locale("", ""), LocaleUtils.toLocale(""));

    // Test valid language only
    assertEquals(new Locale("en", ""), LocaleUtils.toLocale("en"));

    // Test valid language and country
    assertEquals(new Locale("en", "GB"), LocaleUtils.toLocale("en_GB"));

    // Test valid language, country, and variant
    assertEquals(new Locale("en", "GB", "xxx"), LocaleUtils.toLocale("en_GB_xxx"));

    // Test invalid format - too short
    try {
        LocaleUtils.toLocale("e");
        fail("Expected IllegalArgumentException for input 'e'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - missing country
    try {
        LocaleUtils.toLocale("en_");
        fail("Expected IllegalArgumentException for input 'en_'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - invalid country code
    try {
        LocaleUtils.toLocale("en_gb");
        fail("Expected IllegalArgumentException for input 'en_gb'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - missing variant separator
    try {
        LocaleUtils.toLocale("en_GBxxx");
        fail("Expected IllegalArgumentException for input 'en_GBxxx'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }

    // Test invalid format - contains '#'
    try {
        LocaleUtils.toLocale("en_GB#variant");
        fail("Expected IllegalArgumentException for input 'en_GB#variant'");
    } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().contains("Invalid locale format"));
    }
}
```