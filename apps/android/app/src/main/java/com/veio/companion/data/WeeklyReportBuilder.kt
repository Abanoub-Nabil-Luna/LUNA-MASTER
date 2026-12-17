package com.veio.companion.data

/**
 * بناء التقرير الأسبوعي: يحول 7 أيام إحصاءات إلى تقرير نصي
 * عربي مع ملخص واتجاه، بلا أي إرسال — المستخدم يشاركه يدويًا.
 */
class WeeklyReportBuilder(
    private val stats: CompanionStatsDashboard
) {
    data class Report(val lines: List<String>, val totalMessages: Int, val trend: String)

    fun build(last7: List<CompanionStatsDashboard.Day>): Report {
        if (last7.isEmpty()) return Report(listOf("لا بيانات بعد"), 0, "—")
        var totalM = 0; var totalA = 0; var totalE = 0
        for (d in last7) { totalM += d.messages; totalA += d.attachments; totalE += d.errors }
        val half = last7.size / 2
        val firstHalf = last7.take(half).sumOf { it.messages }
        val secondHalf = last7.drop(half).sumOf { it.messages }
        val trend = when {
            secondHalf > firstHalf -> "↑ تصاعد"
            secondHalf < firstHalf -> "↓ تراجع"
            else -> "→ مستقر"
        }
        val lines = mutableListOf<String>()
        lines.add("تقرير أسبوعي — الرفيق")
        lines.add("الرسائل: " + totalM + " | المرفقات: " + totalA + " | الأخطاء: " + totalE)
        for (d in last7) {
            lines.add(d.date + ": رسائل=" + d.messages + " مرفقات=" + d.attachments + " أخطاء=" + d.errors)
        }
        lines.add("الاتجاه: " + trend)
        val err = if (totalM + totalE > 0) (totalE * 100) / (totalM + totalE) else 0
        lines.add("نسبة الأخطاء: " + err + "%")
        return Report(lines, totalM, trend)
    }

    fun buildFromDashboard(days: Int = 7): Report = build(stats.lastDays(days))
}
