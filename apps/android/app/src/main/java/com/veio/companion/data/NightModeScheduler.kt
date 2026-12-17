package com.veio.companion.data

/**
 * مجدول الوضع الليلي: يقرر هل الوضع الليلي سارٍ الآن حسب
 * نافذة زمنية يومية (قد تعبر منتصف الليل). قرار مغلق قابل
 * للاختبار — الوقت يُمرر من الخارج.
 */
class NightModeScheduler(
    private val startMinuteOfDay: Int = 21 * 60,
    private val endMinuteOfDay: Int = 7 * 60
) {
    init {
        require(startMinuteOfDay in 0..1439 && endMinuteOfDay in 0..1439) { "دقائق خارج النطاق" }
    }

    fun isActiveAt(minuteOfDay: Int): Boolean {
        require(minuteOfDay in 0..1439) { "دقيقة خارج النطاق" }
        return if (startMinuteOfDay <= endMinuteOfDay) {
            minuteOfDay in startMinuteOfDay..endMinuteOfDay
        } else {
            minuteOfDay >= startMinuteOfDay || minuteOfDay <= endMinuteOfDay
        }
    }

    /** الدقائق المتبقية حتى تبدأ النافذة التالية. */
    fun minutesUntilStart(minuteOfDay: Int): Int {
        require(minuteOfDay in 0..1439) { "دقيقة خارج النطاق" }
        if (isActiveAt(minuteOfDay)) return 0
        val diff = startMinuteOfDay - minuteOfDay
        return if (diff > 0) diff else diff + 1440
    }

    /** مدة النافذة بالدقائق. */
    fun windowDurationMinutes(): Int {
        val diff = endMinuteOfDay - startMinuteOfDay
        return if (diff >= 0) diff + 1 else diff + 1440 + 1
    }

    /** متابعة تغير النظام الموضوع بدلًا من التطبيق؟ */
    fun shouldFollowSystem(preferSystem: Boolean): Boolean = preferSystem
}
