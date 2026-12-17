package com.veio.companion.data

/**
 * الردود السريعة: قائمة عبارات جاهزة يقترحها الرفيق في المُرسِّل.
 * الحد مغلق (8)، الترتيب حسب الاستخدام الأحدث، بلا تعلم من الخادم —
 * كل شيء محلي على الجهاز.
 */
class QuickReplyModel(
    private val maxReplies: Int = 8
) {
    init { require(maxReplies in 1..20) { "حد الردود بين 1 و20" } }

    private val usage = LinkedHashMap<String, Long>() // نص → آخر استخدام

    /** القائمة الحالية: الأكثر استخدامًا حديثًا أولًا، بحد أقصى. */
    fun suggestions(): List<String> =
        usage.entries.sortedByDescending { it.value }.take(maxReplies).map { it.key }

    fun recordUse(text: String, atMs: Long) {
        val t = clean(text)
        if (t.isBlank()) return
        usage[t] = atMs
        trim()
    }

    fun addSuggestion(text: String): Boolean {
        val t = clean(text)
        if (t.isBlank()) return false
        if (usage.containsKey(t)) return true // موجود — بلا تكرار
        usage[t] = 0L
        trim()
        return true
    }

    fun remove(text: String) {
        usage.remove(clean(text))
    }

    fun size(): Int = usage.size

    fun clear() = usage.clear()

    /** نظافة النص: سطر واحد، حد 80 حرفًا (حد عملي للردود). */
    private fun clean(text: String): String =
        text.replace('\n', ' ').replace('\r', ' ').trim().take(80)

    private fun trim() {
        while (usage.size > maxReplies) {
            // أهجر الأقل استخدامًا/الأقدم.
            val victim = usage.entries.minByOrNull { it.value } ?: break
            usage.remove(victim.key)
        }
    }
}
