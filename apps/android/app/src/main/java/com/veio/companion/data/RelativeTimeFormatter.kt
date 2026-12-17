package com.veio.companion.data

/**
 * زمن نسبي عربي: الآن/قبل دقائق/ساعات/أيام، مع قواعد
 * إفراد وتثنية وجمع مبسطة، وحد أقصى (تاريخ كامل بعده).
 */
class RelativeTimeFormatter(private val maxRelativeDays: Int = 7) {
    private val dayMs = 24L * 60 * 60 * 1000

    fun format(atMs: Long, nowMs: Long): String {
        if (atMs > nowMs) return "الآن" // مستقبلي: نتعامل كالآن
        val diffMs = nowMs - atMs
        val minutes = diffMs / 60_000
        val hours = diffMs / 3_600_000
        val days = diffMs / dayMs
        return when {
            minutes < 1 -> "الآن"
            minutes == 1L -> "قبل دقيقة"
            minutes == 2L -> "قبل دقيقتين"
            minutes < 60 -> "قبل " + minutes + " دقائق"
            hours == 1L -> "قبل ساعة"
            hours == 2L -> "قبل ساعتين"
            hours < 24 -> "قبل " + hours + " ساعات"
            days == 1L -> "أمس"
            days == 2L -> "قبل يومين"
            days <= maxRelativeDays -> "قبل " + days + " أيام"
            else -> "قبل أكثر من " + maxRelativeDays + " أيام"
        }
    }

    /** هل يحتاج تحديث العرض قريبًا (دقيقة قادمة تغير النص)؟ */
    fun needsSoonUpdate(atMs: Long, nowMs: Long): Boolean =
        (nowMs - atMs) < 60_000
}
