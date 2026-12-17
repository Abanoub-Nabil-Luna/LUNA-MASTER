package com.veio.companion.data

/**
 * مرشح عرض السجل: نص حر + أنواع مختارة + نطاق زمني، مع
 * قرار مطابقة واحد لكل حدث وعدّاد نتائج محصور.
 */
class LogViewFilter(
    private val kinds: Set<String> = emptySet(),
    private val freeText: String = "",
    private val fromMs: Long = 0,
    private val toMs: Long = Long.MAX_VALUE
) {
    init {
        require(fromMs >= 0 && toMs >= fromMs) { "نطاق زمني غير صالح" }
    }

    fun matches(kind: String, detail: String, atMs: Long): Boolean {
        if (atMs !in fromMs..toMs) return false
        if (kinds.isNotEmpty() && kind !in kinds) return false
        if (freeText.isNotBlank() && !detail.contains(freeText, ignoreCase = true)) return false
        return true
    }

    fun apply(log: List<SyncEventLog.Ev>, maxResults: Int = 50): List<SyncEventLog.Ev> {
        require(maxResults > 0) { "حد نتائج غير صالح" }
        return log.filter { matches(it.kind, it.detail, it.atMs) }.take(maxResults)
    }

    /** وصف نصي للمرشح النشط للعرض فوق القائمة. */
    fun describe(): String {
        val parts = mutableListOf<String>()
        if (kinds.isNotEmpty()) parts.add("أنواع: " + kinds.sorted().joinToString("، "))
        if (freeText.isNotBlank()) parts.add("نص: " + freeText)
        if (fromMs > 0) parts.add("من زمن محدد")
        if (toMs != Long.MAX_VALUE) parts.add("حتى زمن محدد")
        return if (parts.isEmpty()) "بلا مرشح" else parts.joinToString(" | ")
    }
}
