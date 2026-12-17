package com.veio.companion.data

/**
 * مزامنة ساعة العميل مع الخادم: من فرق زمن نبضة (ts من الخادم مقابل
 * ساعة الجهاز) يقدّر الانحراف ويقرر: سليم/انحراف/خطير، ويصحح الطوابع
 * المحلية عند العرض. بلا بروتوكولات NTP — نبضة الخادم تكفي محليًا.
 */
class CompanionClockSync(
    private val skewWarnMs: Long = 5 * 60 * 1000,        // 5 دقائق
    private val skewCriticalMs: Long = 30 * 60 * 1000    // 30 دقيقة
) {
    data class Estimate(val skewMs: Long, val level: String, val reason: String)

    private var lastSkewMs: Long = 0

    /** يقدّر الانحراف: serverTs (زمن الخادم عند استلام النبضة) مقابل deviceNow. */
    fun estimate(serverTsMs: Long, deviceNowMs: Long): Estimate {
        val skew = deviceNowMs - serverTsMs
        lastSkewMs = skew
        val abs = Math.abs(skew)
        return when {
            abs <= skewWarnMs -> Estimate(skew, "ok", "الساعة متطابقة ضمن " + (skewWarnMs / 60000) + " دقائق")
            abs <= skewCriticalMs -> Estimate(skew, "warn", "انحراف الساعة " + humanize(abs) + " — قد ترفض بعض الطلبات")
            else -> Estimate(skew, "critical", "انحراف كبير: " + humanize(abs) + " — عدّل وقت الجهاز")
        }
    }

    fun lastSkew(): Long = lastSkewMs

    /** يحوّل طابعًا محليًا إلى زمن خادم تقديري (للعرض فقط، لا للتوقيع). */
    fun toServerTime(deviceMs: Long): Long = deviceMs - lastSkewMs

    /** هل التوقيع سيُرفض غالبًا؟ (الانحراف فوق نافذة الخادم التسامحية 2 دقيقة) */
    fun signatureLikelyRejected(): Boolean = Math.abs(lastSkewMs) > 2 * 60 * 1000

    private fun humanize(ms: Long): String {
        val m = ms / 60000
        return if (m >= 60) (m / 60).toString() + " ساعة" else m.toString() + " دقيقة"
    }
}
