package com.veio.companion.data

/**
 * ردود فائقة السرعة (نموذج): شريحة عبارات بضغطة واحدة،
 * ترتيب بالأحدث استخدام، فئات جاهزة، وقص صارم للطول.
 */
class SpeedReplyModel(private val capacity: Int = 12) {
    init { require(capacity in 4..30) { "السعة 4..30" } }

    private val recent = LinkedHashMap<String, Long>()

    /** إضافة/تحديث عبارة: سطر واحد وحد 60 حرفًا. */
    fun use(text: String, nowMs: Long): Boolean {
        val t = clean(text) ?: return false
        recent.remove(t)
        recent[t] = nowMs
        trim()
        return true
    }

    /** إضافة عبارة دون عدّ استخدام (تهيئة أولى). */
    fun seed(text: String): Boolean {
        val t = clean(text) ?: return false
        if (!recent.containsKey(t)) {
            recent[t] = 0L
            trim()
        }
        return true
    }

    fun suggestions(): List<String> =
        recent.entries.sortedByDescending { it.value }.map { it.key }

    fun remove(text: String): Boolean {
        val t = clean(text) ?: return false
        return recent.remove(t) != null
    }

    fun size(): Int = recent.size

    fun clear() = recent.clear()

    private fun trim() {
        while (recent.size > capacity) {
            val victim = recent.entries.minByOrNull { it.value } ?: break
            recent.remove(victim.key)
        }
    }

    private fun clean(text: String): String? {
        val t = text.replace('\n', ' ').replace('\r', ' ').trim().take(60)
        return if (t.isBlank()) null else t
    }
}
