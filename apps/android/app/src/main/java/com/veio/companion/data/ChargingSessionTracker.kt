package com.veio.companion.data

/**
 * متتبع جلسات الشحن: يكتشف بداية/نهاية الشحن من عينات متتالية،
 * ويجمع مدة الجلسة الحالية وعدد الجلسات اليوم — تُغذي سياسة
 * "الرفوق الكبير على الشاحن فقط".
 */
class ChargingSessionTracker {
    data class Session(val startedAtMs: Long, val endedAtMs: Long?, val samplesCount: Int)

    private var current: Session? = null
    private var completedToday = 0
    private var todayKey: Long = -1

    /** يستقبل عينة ويحدّث الحالة. يعيد: started / ended / ongoing / none. */
    fun observe(atMs: Long, charging: Boolean, dayIndex: Long): String {
        rollDayIfNeeded(dayIndex)
        val cur = current
        return when {
            charging && cur == null -> {
                current = Session(atMs, null, 1)
                "started"
            }
            charging && cur != null -> {
                current = cur.copy(samplesCount = cur.samplesCount + 1)
                "ongoing"
            }
            !charging && cur != null -> {
                current = cur.copy(endedAtMs = atMs)
                completedToday++
                val ended = current
                current = null
                if (ended!!.samplesCount >= 2) "ended" else "ended_short"
            }
            else -> "none"
        }
    }

    fun currentSession(): Session? = current

    fun completedTodayCount(): Int = completedToday

    /** مدة الجلسة الحالية بالدقائق أو null. */
    fun currentDurationMinutes(nowMs: Long): Long? {
        val c = current ?: return null
        return (nowMs - c.startedAtMs) / 60_000
    }

    /** هل الرافع الكبير مسموح الآن؟ (شاحن موصول بجلسة جارية) */
    fun bulkUploadAllowed(): Boolean = current != null

    fun resetDay() { completedToday = 0; todayKey = -1 }

    private fun rollDayIfNeeded(dayIndex: Long) {
        if (todayKey == -1L) { todayKey = dayIndex; return }
        if (dayIndex != todayKey) { completedToday = 0; todayKey = dayIndex }
    }
}
