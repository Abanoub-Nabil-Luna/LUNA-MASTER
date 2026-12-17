package com.veio.companion.data

/**
 * قواعد إعادة توجيه (نموذج): حد إعادة توجيه يومي، منع
 * حلقات (رسالة لا تُوجه لمصدرها)، وتتبع عدّاد لكل جهة.
 */
class ForwardRuleModel(private val dailyLimitPerContact: Int = 30) {
    init { require(dailyLimitPerContact in 1..500) { "الحد اليومي 1..500" } }

    private val counters = mutableMapOf<String, Int>()
    private var windowStart = 0L

    /** قرار توجيه رسالة إلى جهة (لا توجيه للمصدر نفسه). */
    fun canForward(sourceContactId: String, targetContactId: String,
                   nowMs: Long): Boolean {
        if (sourceContactId.isBlank() || targetContactId.isBlank()) return false
        if (sourceContactId == targetContactId) return false
        rollWindow(nowMs)
        return (counters[targetContactId] ?: 0) < dailyLimitPerContact
    }

    /** تسجيل توجيه فعلي بعد نجاح الإرسال. */
    fun recordForward(targetContactId: String, nowMs: Long): Boolean {
        if (targetContactId.isBlank()) return false
        rollWindow(nowMs)
        counters[targetContactId] = (counters[targetContactId] ?: 0) + 1
        return true
    }

    private fun rollWindow(nowMs: Long) {
        val day = nowMs / 86_400_000L
        if (day != windowStart) {
            windowStart = day
            counters.clear()
        }
    }

    fun usedToday(contactId: String, nowMs: Long): Int {
        rollWindow(nowMs)
        return counters[contactId] ?: 0
    }

    fun limit(): Int = dailyLimitPerContact
}
