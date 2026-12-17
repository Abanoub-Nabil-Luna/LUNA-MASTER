package com.veio.companion.data

/**
 * فواصل الوقت بين فقاعات الرسائل: «اليوم/أمس/التاريخ» حسب
 * فرق الأيام، وقرار إدراج فاصل بين رسالتين متتاليتين. مغلق —
 * الطوابع الزمنية تُمرر من الخارج.
 */
class TimeDividerModel(
    private val gapMinutes: Long = 30
) {
    init {
        require(gapMinutes > 0) { "فجوة موجبة" }
    }

    private val DAY = 24L * 60 * 60_000L

    /** نص الفاصل بين طابعين (ميلي). */
    fun dividerText(prevMillis: Long, currMillis: Long): String? {
        require(prevMillis >= 0 && currMillis >= 0) { "أزمنة سالبة" }
        if (currMillis < prevMillis) return null
        if (currMillis - prevMillis < gapMinutes * 60_000L) return null
        val days = ((currMillis - prevMillis) / DAY).toInt()
        return when {
            days == 0 -> "اليوم"
            days == 1 -> "أمس"
            days < 7 -> "منذ " + days + " أيام"
            else -> "أقدم"
        }
    }

    /** بداية اليوم الميلي لطابع (لتجميع العناوين). */
    fun dayStart(millis: Long): Long = millis - (millis % DAY)

    /** هل الرسالتان في يومين مختلفين؟ */
    fun crossesDayBoundary(a: Long, b: Long): Boolean = dayStart(a) != dayStart(b)

    /** نص طابع قصير للفقاعة: HH:MM (24 ساعة). */
    fun bubbleTime(millis: Long): String {
        require(millis >= 0) { "زمن سالب" }
        val within = millis % DAY
        val h = (within / (60 * 60_000L)).toInt()
        val m = ((within % (60 * 60_000L)) / 60_000L).toInt()
        return String.format("%02d:%02d", h, m)
    }
}
