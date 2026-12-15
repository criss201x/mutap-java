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
        
        // Test with non-default dstInit and no shift
        long dstInit = 0xFEDCBA9876543210L;
        assertEquals(dstInit | expected, Conversion.intArrayToLong(src, 0, dstInit, 0, 2));
        
        // Test with default dstInit and shift
        int dstPos = 32;
        long shiftedExpected = (expected >> dstPos) & ~((1L << dstPos) - 1);
        assertEquals(shiftedExpected, Conversion.intArrayToLong(src, 0, 0L, dstPos, 2));
        
        // Test with non-default dstInit and shift
        long shiftedDstInit = 0xFEDCBA9876543210L << dstPos;
        assertEquals((shiftedDstInit | shiftedExpected), Conversion.intArrayToLong(src, 0, shiftedDstInit, dstPos, 2));
        
        // Test with insufficient ints to fill the long
        assertThrows(IllegalArgumentException.class, () -> {
            Conversion.intArrayToLong(src, 0, 0L, 0, 3);
        });
    }
}
```