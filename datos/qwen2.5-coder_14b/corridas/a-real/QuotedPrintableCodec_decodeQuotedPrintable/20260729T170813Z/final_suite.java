package org.apache.commons.codec.net;

import org.junit.Test;
import static org.junit.Assert.*;
import org.apache.commons.codec.DecoderException;
import org.junit.Test;
import static org.junit.Assert.*;
import java.util.List;
import java.util.ArrayList;
import java.util.LinkedList;
import java.util.Map;
import java.util.HashMap;
import java.util.TreeMap;
import java.util.AbstractMap;
import java.util.Set;
import java.util.HashSet;
import java.util.TreeSet;
import java.util.Collection;
import java.util.Collections;
import java.util.Arrays;
import java.util.Iterator;
import java.util.Comparator;

public class QuotedPrintableCodecMutapTest {
    @Test
public void test_condition_a() throws DecoderException {
    // Test case: simple quoted-printable encoded string
    byte[] input = "=48=65=6C=6C=6F".getBytes(); // "Hello" in quoted-printable
    byte[] expectedOutput = "Hello".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: string with no encoding
    input = "Hello World".getBytes();
    expectedOutput = "Hello World".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: string with soft line break
    input = "=48=65=6C=\r\n=6C=6F".getBytes(); // "Hello" split by soft line break
    expectedOutput = "Hello".getBytes();
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: empty input
    input = new byte[0];
    expectedOutput = new byte[0];
    assertEquals(expectedOutput, QuotedPrintableCodec.decodeQuotedPrintable(input));

    // Test case: null input
    assertNull(QuotedPrintableCodec.decodeQuotedPrintable(null));
}
}
