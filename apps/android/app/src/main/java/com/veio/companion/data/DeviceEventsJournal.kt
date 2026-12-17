package com.veio.companion.data

/**
 * سجل أحداث الجهاز المُنقّى (نظام #21).
 *
 * سجل تشخيصي حي في الذاكرة لما يفعله الرفيق (إقران، رفع، فشل شبكة، فتح
 * إشعار) — append-only مع دوران بسعة صريحة، ووصول قراءة فقط بأحدث
 * أولًا. التقنية الحمراء هنا إلزامية: أي تفصيل نصي طويل أو يشبه بيانات
 * تحقق (سلاسل hex طويلة، رموز، مفاتيح) يُستبدل بعلامة قص قبل أن يدخل
 * السجل — حتى لو استُخرج السجل كله فلا شيء حساس فيه.
 *
 * الخصوصية: السجل في الذاكرة فقط ولا يُصدَّر ولا يُرسل. أنواع الأحداث
 * مغلقة (Enum-safe strings) بلا نص حر.
 */
class DeviceEventsJournal(
    private val capacity: Int = 200,
    private val maxDetailChars: Int = 80
) {
    init {
        require(capacity in 10..1000) { "سعة السجل بين 10 و 1000" }
        require(maxDetailChars in 20..200) { "حد التفصيل بين 20 و 200 حرف" }
    }

    object Types {
        const val PAIRED = "paired"
        const val UNPAIRED = "unpaired"
        const val UPLOAD_ATTEMPT = "upload_attempt"
        const val UPLOAD_OK = "upload_ok"
        const val UPLOAD_FAILED = "upload_failed"
        const val SYNC_SKIPPED = "sync_skipped"
        const val NOTIFICATION_OPENED = "notification_opened"
        const val SIGNING_REJECTED = "signing_rejected"

        val ALL: Set<String> = setOf(
            PAIRED, UNPAIRED, UPLOAD_ATTEMPT, UPLOAD_OK, UPLOAD_FAILED,
            SYNC_SKIPPED, NOTIFICATION_OPENED, SIGNING_REJECTED
        )
    }

    data class Event(
        val type: String,
        val atMs: Long,
        val detail: String
    )

    private val events = ArrayDeque<Event>()

    /** إلحاق حدث: نوع معروف إلزاميًا، وتفصيل منقّى حتميًا. */
    @Synchronized
    fun append(type: String, atMs: Long, detail: String = "") {
        require(type in Types.ALL) { "نوع حدث غير معروف: " + type }
        events.addLast(Event(type, atMs, redact(detail)))
        while (events.size > capacity) events.removeFirst()
    }

    /** أحدث الأحداث أولًا حتى حد. */
    @Synchronized
    fun recent(limit: Int = 50): List<Event> {
        val bounded = limit.coerceIn(1, capacity)
        return events.asReversed().take(bounded).map { Event(it.type, it.atMs, it.detail) }
    }

    /** عدّ الأحداث لكل نوع (للعرض والتشخيص). */
    @Synchronized
    fun countByType(): Map<String, Int> {
        val counts = HashMap<String, Int>()
        for (event in events) counts[event.type] = (counts[event.type] ?: 0) + 1
        return counts
    }

    @Synchronized
    fun size(): Int = events.size

    @Synchronized
    fun clear() = events.clear()

    // ---------- التقنية الحمراء ----------

    /**
     * تنقية تفصيل الحدث: قص الطويل، وتحييد أي تسلسل يشبه بيانات تحقق
     * (hex طويل، base64 طويل، bearer، رمز إقران بأبجدية الخادم 6+).
     */
    private fun redact(detail: String): String {
        var text = detail.replace(Regex("\\s+"), " ").trim()
        if (text.length > maxDetailChars) text = text.take(maxDetailChars) + "…"
        // hex ≥ 16 خانة → علامة.
        text = text.replace(Regex("[0-9a-fA-F]{16,}"), "[أُزيل]")
        // base64 ≥ 24 حرفًا بلا مسافات → علامة.
        text = text.replace(Regex("[A-Za-z0-9+/=]{24,}"), "[أُزيل]")
        // رموز إقران بأبجدية الخادم (بلا I/1/O/0) بطول ≥ 6 كلمة كاملة → علامة.
        text = text.replace(Regex("\\b[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6,}\\b"), "[رمز]")
        return text
    }
}
