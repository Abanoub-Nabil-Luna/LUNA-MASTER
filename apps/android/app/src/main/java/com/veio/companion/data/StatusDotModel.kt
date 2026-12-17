package com.veio.companion.data

/**
 * نقطة حالة صغيرة: لون ونبض (وميض) للعرض في الشريط العلوي،
 * قرار النبض مغلق (توهين زمني بعد حدث).
 */
class StatusDotModel(private val pulseMs: Long = 3_000) {
    private var lastEventMs = 0L
    private var eventColor = "gray"

    fun onEvent(color: String, nowMs: Long): Boolean {
        if (color !in setOf("green", "yellow", "red")) return false
        eventColor = color
        lastEventMs = nowMs
        return true
    }

    fun color(nowMs: Long): String = eventColor

    /** نبض نشط خلال نافذة بعد الحدث. */
    fun pulsing(nowMs: Long): Boolean =
        lastEventMs != 0L && nowMs - lastEventMs < pulseMs

    /** فترة النبض الحالية (1..3) للتحريك. */
    fun pulsePhase(nowMs: Long): Int {
        if (!pulsing(nowMs)) return 0
        val elapsed = (nowMs - lastEventMs) % 900
        return when {
            elapsed < 300 -> 1
            elapsed < 600 -> 2
            else -> 3
        }
    }
}
