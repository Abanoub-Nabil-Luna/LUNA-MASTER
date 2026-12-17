package com.veio.companion.data

/**
 * حاسبة ساعات الهدوء: نافذة يومية صامتة للإشعارات (مثل 23:00→07:00
 * تعبر منتصف الليل). كل الحسابات بالدقائق منذ منتصف الليل، الزمن محقون.
 */
class QuietHoursCalculator(
    private val fromMinute: Int,   // بداية الصمت منذ منتصف الليل
    private val toMinute: Int      // نهاية الصمت منذ منتصف الليل
) {
    init {
        require(fromMinute in 0..1439) { "بداية 0..1439" }
        require(toMinute in 0..1439) { "نهاية 0..1439" }
    }

    companion object {
        fun fromHours(fromHour: Int, toHour: Int): QuietHoursCalculator {
            require(fromHour in 0..23 && toHour in 0..23) { "ساعات 0..23" }
            return QuietHoursCalculator(fromHour * 60, toHour * 60)
        }
    }

    fun crossesMidnight(): Boolean = fromMinute > toMinute

    /** هل الدقيقة المعطاة داخل الصمت؟ */
    fun isQuiet(minuteOfDay: Int): Boolean {
        require(minuteOfDay in 0..1439) { "الدقيقة 0..1439" }
        return if (fromMinute == toMinute) {
            false // نافذة صفرية = لا هدوء
        } else if (crossesMidnight()) {
            minuteOfDay >= fromMinute || minuteOfDay < toMinute
        } else {
            minuteOfDay >= fromMinute && minuteOfDay < toMinute
        }
    }

    /** الدقائق حتى نهاية الصمت (0 إذا لسنا في الصمت). */
    fun minutesUntilEnd(minuteOfDay: Int): Int {
        if (!isQuiet(minuteOfDay)) return 0
        return if (crossesMidnight()) {
            val to = toMinute
            val diff = to - minuteOfDay
            if (diff > 0) diff else diff + 1440
        } else {
            toMinute - minuteOfDay
        }
    }

    /** وصف عربي للنافذة. */
    fun describe(): String {
        fun hm(m: Int) = String.format("%02d:%02d", m / 60, m % 60)
        return "الهدوء من " + hm(fromMinute) + " إلى " + hm(toMinute)
    }
}
