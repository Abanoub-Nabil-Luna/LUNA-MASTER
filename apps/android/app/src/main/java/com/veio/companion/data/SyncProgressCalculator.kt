package com.veio.companion.data

/**
 * شريط تقدم المزامنة: يجمع مرحلة من عناصر الطابور إلى نسبة مئوية
 * ورسالة عربية. لا حالة داخلية معقدة — حساب نقي من مدخلات العد.
 */
class SyncProgressCalculator {

    data class Progress(val percent: Int, val label: String, val phase: String)

    fun compute(done: Int, total: Int, phase: String): Progress {
        val safeTotal = maxOf(1, total)
        val safeDone = done.coerceIn(0, safeTotal)
        val pct = (safeDone * 100) / safeTotal
        val label = when {
            total == 0 -> "لا شيء للمزامنة"
            pct == 0 -> "بدأت المزامنة…"
            pct >= 100 -> "اكتملت المزامنة"
            else -> "جارٍ " + safeDone + " من " + total + " (" + pct + "%)"
        }
        return Progress(pct, label, phase.take(30))
    }

    /** تقدّم من طابور حقيقي (بانتظار/فاشل/منجز). */
    fun fromQueue(pending: Int, failed: Int, done: Int): Progress {
        val total = pending + failed + done
        return compute(done, total, if (failed > 0) "بفشل " + failed else "سليم")
    }

    /** وصف مرحلة عربي ثابت. */
    fun phaseLabel(phase: String): String = when (phase) {
        "upload" -> "رفع المرفقات"
        "poll" -> "سحب الرسائل والإشعارات"
        "flush" -> "تصريف السجلات"
        else -> "تحضير"
    }
}
