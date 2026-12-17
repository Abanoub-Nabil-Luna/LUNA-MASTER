package com.veio.companion.data

/**
 * نموذج تأجيل الإشعارات: المستخدم يؤجل تنبيهًا لفترات
 * محصورة (15د/ساعة/غدًا)، والقرار المحلي صريح بلا خدمات
 * خلفية هنا.
 */
class NotificationSnoozeModel(private val nowMs: Long = 0) {
    enum class Duration(val ms: Long, val label: String) {
        M15(15 * 60_000L, "١٥ دقيقة"),
        H1(60 * 60_000L, "ساعة"),
        TOMORROW(24 * 60 * 60_000L, "غدًا")
    }

    data class Snoozed(val id: String, val wakeAtMs: Long, val duration: Duration)

    private val snoozed = HashMap<String, Snoozed>()

    fun snooze(id: String, nowMs: Long, d: Duration): Snoozed? {
        if (id.isBlank()) return null
        val s = Snoozed(id, nowMs + d.ms, d)
        snoozed[id] = s
        return s
    }

    /** معرفات التي حان وقتها للإظهار مجددًا. */
    fun due(nowMs: Long): List<String> =
        snoozed.values.filter { it.wakeAtMs <= nowMs }.map { it.id }.sorted()

    fun cancel(id: String): Boolean = snoozed.remove(id) != null

    fun wakeAt(id: String): Long? = snoozed[id]?.wakeAtMs

    fun clearDue(nowMs: Long): Int {
        val due = due(nowMs)
        due.forEach { snoozed.remove(it) }
        return due.size
    }

    fun size(): Int = snoozed.size
}
