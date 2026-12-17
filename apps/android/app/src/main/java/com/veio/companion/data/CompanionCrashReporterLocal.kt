package com.veio.companion.data

/**
 * مراسل أعطال محلي: يبني تقرير عطل نصيًا (استثناء + آخر سطور
 * السجل + سياق إصدار) ويقرر: هل يُعرض للمستخدم زر "أرسل
 * التقرير" — بلا أي إرسال تلقائي، الخصوصية أولًا.
 */
class CompanionCrashReporterLocal(
    private val appVersion: String = "1.0.0",
    private val maxReportChars: Int = 4_000
) {
    data class CrashReport(val title: String, val body: String, val shareable: Boolean)

    private val ring = LogRingBuffer(capacity = 128)
    private var crashCount = 0

    fun log(line: String) = ring.append(line)

    fun buildReport(throwable: Throwable, nowMs: Long, extraContext: String = ""): CrashReport {
        crashCount++
        val sb = StringBuilder()
        sb.append("تقرير عطل #").append(crashCount).append("\n")
        sb.append("الإصدار: ").append(appVersion).append("\n")
        sb.append("الزمن(ms): ").append(nowMs).append("\n")
        sb.append("الاستثناء: ").append(throwable.javaClass.simpleName).append(": ")
            .append(throwable.message ?: "").append("\n")
        if (extraContext.isNotBlank()) sb.append("سياق: ").append(extraContext).append("\n")
        sb.append("--- آخر السجلات ---\n")
        for (l in ring.last(20)) sb.append(l).append("\n")
        var body = sb.toString()
        if (body.length > maxReportChars) body = body.take(maxReportChars) + "…(مقطوع)"
        return CrashReport(
            title = "عطل: " + throwable.javaClass.simpleName,
            body = body,
            shareable = body.length <= maxReportChars
        )
    }

    fun crashCountValue(): Int = crashCount

    fun clearLogs() = ring.clear()
}
