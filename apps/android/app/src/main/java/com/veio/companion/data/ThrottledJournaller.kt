package com.veio.companion.data

/**
 * مجمّع سجل مقيَّد: يمنع إغراق سجل الأحداث بتكرار نفس السطر —
 * يسمح بمرة كل نافذة زمنية لكل مفتاح. JVM خالص، الزمن محقون.
 */
class ThrottledJournaller(
    private val sink: (String) -> Unit,
    private val windowMs: Long = 30_000,
    private val maxKeys: Int = 64
) {
    init {
        require(windowMs > 0) { "النافذة موجبة" }
        require(maxKeys > 0) { "حد المفاتيح موجب" }
    }

    private val lastAt = HashMap<String, Long>()

    /** يكتب السطر إن مضى windowMs منذ آخر كتابة بنفس المفتاح. يعيد هل كُتب. */
    fun log(key: String, line: String, nowMs: Long): Boolean {
        val last = lastAt[key]
        if (last != null && nowMs - last < windowMs) return false
        if (last == null && lastAt.size >= maxKeys) {
            // أهجر أقدم مفتاح (LRU مبسط بالبحث الخطي — الحد صغير).
            val oldest = lastAt.entries.minByOrNull { it.value }
            if (oldest != null) lastAt.remove(oldest.key)
        }
        lastAt[key] = nowMs
        sink(line)
        return true
    }

    fun trackedKeys(): Int = lastAt.size

    fun reset() = lastAt.clear()
}
