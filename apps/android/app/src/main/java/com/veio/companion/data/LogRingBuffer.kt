package com.veio.companion.data

/**
 * حلقة سجل ذات سعة ثابتة: آخر N سطرًا فقط في الذاكرة، آمنة
 * القراءة المتزامنة الشكل، بلا نمو لا نهائي يستهلك بطارية/مساحة.
 */
class LogRingBuffer(private val capacity: Int = 256) {
    private val buf = ArrayDeque<String>(capacity)
    private var dropped = 0L

    fun append(line: String) {
        if (line.isBlank()) return
        val trimmed = if (line.length > 512) line.take(512) + "…" else line
        while (buf.size >= capacity) {
            buf.removeFirst()
            dropped++
        }
        buf.addLast(trimmed)
    }

    fun snapshot(): List<String> = buf.toList()

    fun last(n: Int): List<String> = buf.toList().takeLast(n.coerceAtLeast(0))

    fun size(): Int = buf.size

    fun droppedCount(): Long = dropped

    fun clear() {
        buf.clear()
        dropped = 0
    }

    /** تفريغ نصي سريع لعرضه في شاشة التشخيص. */
    fun dump(): String = buf.joinToString("\n")
}
