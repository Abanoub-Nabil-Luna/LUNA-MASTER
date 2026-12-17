package com.veio.companion.data

/**
 * كاش معاينات الوسائط: يحدد ماذا يُخزن محليًا للمعرض (بصمة، أبعاد،
 * عمر) وبحد أقصى مغلق. لا يخزن أبدًا محتوى الوسيط نفسه — فقط بياناته
 * الوصفية. القرار: تخزين/إهجار بحسب الحد والعمر.
 */
class MediaPreviewCache(
    private val maxEntries: Int = 200,
    private val maxAgeMs: Long = 7L * 24 * 60 * 60 * 1000
) {
    init {
        require(maxEntries > 0) { "حد الإدخالات موجب" }
        require(maxAgeMs > 0) { "العمر موجب" }
    }

    data class Entry(
        val key: String,          // بصمة المرفق
        val width: Int,
        val height: Int,
        val cachedAtMs: Long
    )

    private val map = LinkedHashMap<String, Entry>()

    data class PutResult(val stored: Boolean, val reason: String)

    /** يخزن إدخال وصفًا: يرفض المفاتيح الفارغة والأبعاد السالبة. */
    fun put(key: String, width: Int, height: Int, nowMs: Long): PutResult {
        if (key.isBlank()) return PutResult(false, "مفتاح فارغ")
        if (width <= 0 || height <= 0) return PutResult(false, "أبعاد غير صالحة")
        map[key] = Entry(key, width, height, nowMs)
        trim(nowMs)
        return PutResult(true, "مخزنة")
    }

    fun get(key: String, nowMs: Long): Entry? {
        val e = map[key] ?: return null
        if (nowMs - e.cachedAtMs > maxAgeMs) {
            map.remove(key)
            return null
        }
        return e
    }

    fun size(): Int = map.size

    fun clearExpired(nowMs: Long): Int {
        val before = map.size
        map.entries.removeAll { nowMs - it.value.cachedAtMs > maxAgeMs }
        return before - map.size
    }

    private fun trim(nowMs: Long) {
        while (map.size > maxEntries) {
            val oldest = map.entries.minByOrNull { it.value.cachedAtMs } ?: break
            map.remove(oldest.key)
        }
    }
}
