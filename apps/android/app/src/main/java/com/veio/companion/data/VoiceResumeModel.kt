package com.veio.companion.data

/**
 * استئناف تشغيل الرسائل الصوتية: حفظ موضع إيقاف لكل ملاحظة
 * صوتية بسقف إدخالات (LRU)، وقرار الاستئناف أو البدء من أول.
 * مغلق — المشغل الفعلي في طبقة أخرى.
 */
class VoiceResumeModel(
    private val maxEntries: Int = 20,
    private val resumeTailMillis: Long = 2_000
) {
    init {
        require(maxEntries >= 1) { "سقف موجب" }
        require(resumeTailMillis >= 0) { "ذيل غير سالب" }
    }

    private val positions = LinkedHashMap<String, Long>() // معرف → موضع

    /** حفظ موضع عند الإيقاف (LRU). */
    fun savePosition(voiceId: String, positionMillis: Long, durationMillis: Long): Boolean {
        require(voiceId.isNotBlank()) { "معرف الصوت مطلوب" }
        require(positionMillis >= 0 && durationMillis > 0) { "أزمنة صالحة" }
        if (positionMillis >= durationMillis) {
            positions.remove(voiceId)
            return true // انتهى: لا استئناف
        }
        if (voiceId !in positions && positions.size >= maxEntries) {
            val eldest = positions.entries.iterator()
            eldest.next(); eldest.remove()
        }
        positions[voiceId] = positionMillis
        return true
    }

    /** موضع الاستئناف: المحفوظ إن بعد الذيل، وإلا صفر. */
    fun resumeAt(voiceId: String): Long {
        val p = positions[voiceId] ?: return 0L
        return if (p > resumeTailMillis) p else 0L
    }

    /** هل توجد نقطة استئناف فعلية؟ (لعرض نص «استئناف») */
    fun hasResume(voiceId: String): Boolean = resumeAt(voiceId) > 0L

    /** إتمام تشغيل: حذف الموضع. */
    fun markFinished(voiceId: String): Boolean =
        positions.remove(voiceId) != null

    fun count(): Int = positions.size
}
