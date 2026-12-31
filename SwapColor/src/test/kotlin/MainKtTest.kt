package org.anjo

import kotlin.test.Test
import kotlin.test.assertContentEquals

class MainKtTest {
    @Test
    fun `should swap only pixel bytes when header is longer than 54 bytes`() {
        // given
        val header = ByteArray(66) { it.toByte() }
        byteArrayOf(66, 0, 0, 0).copyInto(header, 10)
        val input = header + byteArrayOf(1, 2, 3, 4)

        // when
        val result = swapPixelBytes(input)

        // then
        assertContentEquals(header + byteArrayOf(2, 1, 4, 3), result)
    }
}
