package com.veio.companion.data

/**
 * سجل المكالمات الصوتية/المرئية: إدخالات (واردة/صادرة/فائتة)،
 * تجميع للعدد والمدة، وسطر ملخص عربي. مغلق — الاتصال
 * الفعلي في طبقة أخرى.
 */
class CallLogModel {
    enum class Kind { INCOMING, OUTGOING, MISSED }

    data class Entry(val conversationId: String, val kind: Kind,
                     val durationSec: Long, val atMillis: Long)

    private val entries = ArrayList<Entry>()

    /** تسجيل مكالمة (فائتة بلا مدة). */
    fun log(conversationId: String, kind: Kind, durationSec: Long, atMillis: Long): Boolean {
        require(conversationId.isNotBlank()) { "معرف المحادثة مطلوب" }
        require(durationSec >= 0) { "مدة غير سالبة" }
        require(atMillis >= 0) { "زمن سالب" }
        if (kind == Kind.MISSED && durationSec > 0) return false
        entries.add(Entry(conversationId, kind, durationSec, atMillis))
        return true
    }

    /** إجمالي المكالمات لكل نوع. */
    fun counts(): Map<Kind, Int> {
        val m = HashMap<Kind, Int>()
        for (e in entries) m[e.kind] = (m[e.kind] ?: 0) + 1
        return m
    }

    /** إجمالي مدة المكالمات المنجزة بالدقائق. */
    fun totalMinutes(): Long = entries.sumOf { it.durationSec } / 60

    /** مكالمات محادثة معينة مرتبة بالأحدث. */
    fun forConversation(conversationId: String): List<Entry> =
        entries.filter { it.conversationId == conversationId }.sortedByDescending { it.atMillis }

    /** سطر الملخص: «3 مكالمات (فائتة: 1) — 12 دقيقة». */
    fun summaryLine(): String {
        val missed = counts()[Kind.MISSED] ?: 0
        return entries.size.toString() + " مكالمات (فائتة: " + missed + ") — " + totalMinutes() + " دقيقة"
    }

    fun size(): Int = entries.size

    fun clear(): Int {
        val n = entries.size
        entries.clear()
        return n
    }
}
