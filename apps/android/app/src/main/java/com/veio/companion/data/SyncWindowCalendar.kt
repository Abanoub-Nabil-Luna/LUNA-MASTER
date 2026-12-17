package com.veio.companion.data

/**
 * تقويم نوافذ المزامنة: يحدد متى تسمح المزامنة الخلفية بجداول يومية
 * (نافذة نشاط) وأيام إجازة مضافة. القرار مغلق بالساعة المحقونة.
 * الساعة بصيغة 0..23 (ساعة اليوم) و0..6 (يوم الأسبوع: 0=الاثنين).
 */
class SyncWindowCalendar(
    private val activeFromHour: Int = 8,
    private val activeToHour: Int = 23,   // غير شامل
    private val exemptDays: Set<Int> = emptySet()
) {
    init {
        require(activeFromHour in 0..23) { "ساعة البداية 0..23" }
        require(activeToHour in 1..24) { "ساعة النهاية 1..24" }
        require(exemptDays.all { it in 0..6 }) { "أيام الأسبوع 0..6" }
    }

    data class WindowDecision(val allowed: Boolean, val reason: String, val nextAllowedInMinutes: Long?)

    /** قرار النافذة عند ساعة/يوم معينين. */
    fun decide(hourOfDay: Int, dayOfWeek: Int): WindowDecision {
        require(hourOfDay in 0..23) { "الساعة 0..23" }
        require(dayOfWeek in 0..6) { "اليوم 0..6" }
        if (dayOfWeek in exemptDays) {
            return WindowDecision(false, "يوم إجازة مضاف", minutesUntilNextActive(dayOfWeek = (dayOfWeek + 1) % 7, hour = activeFromHour, dayBoundary = true))
        }
        if (hourOfDay in activeFromHour until activeToHour) {
            return WindowDecision(true, "داخل نافذة النشاط", null)
        }
        // خارج النافذة: احسب الدقائق حتى الفتح.
        val wait = if (hourOfDay >= activeToHour) {
            (24 - hourOfDay + activeFromHour) * 60L
        } else {
            (activeFromHour - hourOfDay) * 60L
        }
        return WindowDecision(false, "خارج نافذة النشاط", wait)
    }

    private fun minutesUntilNextActive(dayOfWeek: Int, hour: Int, dayBoundary: Boolean): Long {
        // تبسيط: الإجازة تفتح عند بداية أول يوم نشط تالٍ — حساب دقائق تقريبي باليوم.
        var d = dayOfWeek
        var days = 1
        while (d in exemptDays && days < 7) { d = (d + 1) % 7; days++ }
        return days * 24L * 60 - hour * 60L
    }

    /** هل النافذة شبه مغلقة؟ (نافذة أقل من ساعتين — لا تستحق بدء نقل كبير) */
    fun windowTooShortForBulk(): Boolean = (activeToHour - activeFromHour) < 2

    /** ملخص نصي للعرض. */
    fun describe(): String {
        val days = if (exemptDays.isEmpty()) "كل الأيام"
        else "إجازة: " + exemptDays.sorted().joinToString(", ")
        return "النشاط من " + activeFromHour + ":00 إلى " + activeToHour + ":00 — " + days
    }
}
