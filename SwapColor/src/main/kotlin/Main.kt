package org.anjo

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

private const val DATA_OFFSET_POSITION = 10

fun main(args: Array<String>) {
    val files = args.firstOrNull()?.let(::File)?.listFiles { file -> file.extension == "bmp" }
    if (files == null) {
        println("Usage: SwapColor <folder with .bmp files>")
        return
    }
    files.forEach { file ->
        file.writeBytes(swapPixelBytes(file.readBytes()))
        println("Swapped ${file.name}")
    }
}

internal fun swapPixelBytes(bmp: ByteArray): ByteArray {
    val start = ByteBuffer.wrap(bmp).order(ByteOrder.LITTLE_ENDIAN).getInt(DATA_OFFSET_POSITION)
    val swapped = bmp.copyOf()
    for (i in start until bmp.size - 1 step 2) {
        swapped[i] = bmp[i + 1]
        swapped[i + 1] = bmp[i]
    }
    return swapped
}
