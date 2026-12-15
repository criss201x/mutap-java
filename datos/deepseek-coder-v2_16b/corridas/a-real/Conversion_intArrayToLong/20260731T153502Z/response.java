 ```java
import org.junit.Test;
import static org.junit.Assert.*;

public class ConversionTest {
    @Test
    public void testIntArrayToLong() {
        int[] src = {0x12345678, 0x9ABCDEF0};
        long expected = 0x78563412L; // Expected result for the given input
        
        long actual = Conversion.intArrayToLong(src, 0, 0L, 0, 2);
        assertEquals(expected, actual);
    }
}
```