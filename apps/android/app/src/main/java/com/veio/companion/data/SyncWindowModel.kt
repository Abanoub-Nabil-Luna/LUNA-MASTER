package com.veio.companion.data

/**
 * نافذة مزامنة مسموحة: أوقات تُنفَّذ فيها المزامنة الخلفية،
 * مع احترام وضع التوفير والفترات الهادئة. القرار مغلق —
 * الجدولة الفعلية على الجهاز لاحقًا.
 */
class SyncWindowModel(
    private val quietStartMin: Int = 1 * 60,   // 01:00
    private val quietEndMin: Int = 6 * 60      // 06:00
) {
    /** هل الدقيقة ضمن الفترة الهادئة (قد تعبر منتصف الليل)؟ */
    fun isQuiet(minuteOfDay: Int): Boolean {
        require(minuteOfDay in 0..1439) { "دقيقة خارج النطاق" }
        return if (quietStartMin <= quietEndMin) minuteOfDay in quietStartMin..quietEndMin
        else minuteOfDay >= quietStartMin || minuteOfDay <= quietEndMin
    }

    /** قرار المزامنة الآن: لا مزامنة في الهادئ أو التوفير أو الأوفلاين. */
    fun allowNow(minuteOfDay: Int, saverOn: Boolean, serverUp: Boolean, force: Boolean = false): Boolean {
        require(minuteOfDay in 0..1439) { "دقيقة خارج النطاق" }
        if (!serverUp) return false
        if (force) return true
        if (saverOn) return false
        return !isQuiet(minuteOfDay)
    }

    /** أول دقيقة مسموحة بعد الآن (للمسح الكسول). */
    fun nextAllowed(minuteOfDay: Int): Int {
        var m = minuteOfDay
        for (i in 0..1439) {
            if (!isQuiet((m + i) % 1440)) return (m + i) % 1440
        }
        return m
    }

    fun quietDurationMinutes(): Int {
        val diff = quietEndMin - quietStartMin
        return if (diff >= 0) diff + 1 else diff + 1440 + 1
    }
}
