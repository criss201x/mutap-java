 ```java
import org.junit.Test;
import static org.junit.Assert.*;

public class ConversionTest {
    @Test
    public void testIntArrayToLong() {
        int[] src = {0x12345678, 0x9ABCDEF0};
        long expected = 0xEFCDAB8912345678L;
        
        // Test with default dstInit and no shift
        assertEquals(expected, Conversion.intArrayToLong(src, 0, 0L, 0, 2));
        
        // Test with non-default dstInit and some shift
        long expectedShifted = 0xEFCDAB8912345678L << 16;
        assertEquals(expectedShifted, Conversion.intArrayToLong(src, 0, 0xFEDCBA9876543210L, 16, 2));
        
        // Test with default dstInit and shift within a single int
        long expectedWithinInt = (0x12345678L << 16) | 0x9ABCDEF0L;
        assertEquals(expectedWithinInt, Conversion.intArrayToLong(src, 0, 0L, 16, 2));
        
        // Test with dstInit and shift within a single int but different values
        long expectedDifferentValues = (0x9ABCDEF0L << 16) | 0x12345678L;
        assertEquals(expectedDifferentValues, Conversion.intArrayToLong(src, 0, 0xFEDCBA9876543210L, 16, 2));
        
        // Test with insufficient ints to fill the long
        try {
            Conversion.intArrayToLong(new int[]{0x12345678}, 0, 0L, 0, 1);
            fail("Expected IllegalArgumentException");
        } catch (IllegalArgumentException e) {
            // Expected exception
        }
        
        // Test with null src array
        try {
            Conversion.intArrayToLong(null, 0, 0L, 0, 2);
            fail("Expected NullPointerException");
        } catch (NullPointerException e) {
            // Expected exception
        }
    }
}
```