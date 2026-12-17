package com.veio.companion.data

/**
 * نموذج تشخيص الرفيق: يجمع حالة الاتصال والطابور والميزانية والبطارية
 * في تقرير نصي واحد قابل للعرض على الشاشة أو إرساله بالسجل.
 * JVM خالص — لا Android SDK.
 */
class CompanionDiagnosticsModel {

    data class Snapshot(
        val serverReachable: Boolean,
        val circuitState: String,
        val queuedUploads: Int,
        val failedUploads: Int,
        val retryTokens: Int,
        val batteryPercent: Int,
        val chargerPlugged: Boolean,
        val bytesSentToday: Long,
        val oldestQueueAgeMs: Long
    )

    data class Line(val severity: String, val text: String)

    /** يبني التقرير: أسطر بترتيب ثابت، بلا حقن نص من خارج القرارات. */
    fun render(s: Snapshot, nowMs: Long): List<Line> {
        val lines = mutableListOf<Line>()
        lines += if (s.serverReachable) Line("ok", "الاتصال بالخادم متاح")
        else Line("bad", "الاتصال بالخادم غير متاح")
        lines += Line("info", "حالة الدارة: " + s.circuitState)

        when {
            s.queuedUploads == 0 && s.failedUploads == 0 ->
                lines += Line("ok", "لا مرفقات منتظرة")
            s.failedUploads > 0 ->
                lines += Line("bad", "مرفقات فاشلة: " + s.failedUploads + " (بانتظار إعادة محاولة ضمن الميزانية)")
            else ->
                lines += Line("info", "مرفقات في الطابور: " + s.queuedUploads)
        }

        if (s.oldestQueueAgeMs > 30L * 60 * 1000 && s.queuedUploads > 0) {
            lines += Line("warn", "أقدم عنصر في الطابور عمره أكثر من 30 دقيقة — افحص الاتصال")
        }

        lines += when {
            s.retryTokens <= 0 -> Line("warn", "ميزانية إعادة المحاولة مستنفدة مؤقتًا")
            s.retryTokens < 3 -> Line("info", "ميزانية إعادة المحاولة منخفضة: " + s.retryTokens)
            else -> Line("ok", "ميزانية إعادة المحاولة جيدة")
        }

        lines += when {
            s.chargerPlugged -> Line("ok", "الشاحن موصول — مزامنة كاملة مسموحة")
            s.batteryPercent <= 10 -> Line("bad", "البطارية حرجة (" + s.batteryPercent + "%) — المزامنة متوقفة")
            s.batteryPercent <= 25 -> Line("warn", "البطارية منخفضة (" + s.batteryPercent + "%) — مزامنة مصغرة")
            else -> Line("ok", "البطارية كافية (" + s.batteryPercent + "%)")
        }

        val mb = s.bytesSentToday / (1024L * 1024L)
        lines += if (mb > 200) Line("warn", "البيانات المرسلة اليوم كبيرة: " + mb + " ميجابايت")
        else Line("info", "البيانات المرسلة اليوم: " + mb + " ميجابايت")

        return lines
    }

    /** سطر نصي واحد للسجل — بلا أسطر جديدة (يمنع كسر التنسيق في اللوج). */
    fun toJournalLine(s: Snapshot, nowMs: Long): String {
        val rendered = render(s, nowMs)
        val worst = if (rendered.any { it.severity == "bad" }) "bad"
            else if (rendered.any { it.severity == "warn" }) "warn" else "ok"
        return "diag=" + worst + ";queue=" + s.queuedUploads +
            ";failed=" + s.failedUploads + ";tokens=" + s.retryTokens +
            ";battery=" + s.batteryPercent
    }
}
