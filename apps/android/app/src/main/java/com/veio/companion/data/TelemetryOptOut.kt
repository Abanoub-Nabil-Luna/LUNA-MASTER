package com.veio.companion.data

/**
 * رفض القياس عن بُعد (Telemetry Opt-Out): عقد صريح مزدوج — التطبيق
 * لا يرسل أي قياسات إلى أي طرف خارجي أبدًا. الصف يوفر واجهة عرض
 * الحالة للمستخدم وقرار "هل يسمح بعملية شبكة الآن" الذي يفحص كل
 * طلب شبكة ضد قائمة نطاقات مسموحة (الخادم المحلي فقط).
 */
class TelemetryOptOut {

    /** النطاقات المسموح الاتصال بها — الخادم المحلي وأنماط خاصة فقط. */
    private val allowedHostPatterns = listOf(
        "localhost", "127.", "10.", "192.168.", "172.16.", "172.17.", "172.18.",
        "172.19.", "172.20.", "172.21.", "172.22.", "172.23.", "172.24.",
        "172.25.", "172.26.", "172.27.", "172.28.", "172.29.", "172.30.",
        "172.31.", "100.64.", "100.65.", "100.66.", "100.67.", "100.68.",
        "100.69.", "100.70.", "100.71.", "100.72.", "100.73.", "100.74."
    )

    data class Verdict(val allowed: Boolean, val reason: String)

    /** قرار URL كامل: مضيف محلي/خاص فقط — كل ما عداها رفض صريح. */
    fun allowsUrl(url: String): Verdict {
        val host = extractHost(url) ?: return Verdict(false, "رابط بلا مضيف واضح")
        val allowed = allowedHostPatterns.any { host.startsWith(it) } || host == "localhost"
        return if (allowed) Verdict(true, "مضيف محلي/خاص مسموح: " + host)
        else Verdict(false, "مضيف خارجي مرفوض (لا قياس عن بُعد): " + host)
    }

    /** نص صريح لشاشة الخصوصية. */
    fun privacyStatement(): String =
        "هذا التطبيق لا يرسل أي بيانات إلى أي خادم خارجي. كل الاتصالات " +
            "مع خادمك المحلي فقط، وبإذنك الصريح لكل وظيفة."

    /** سطر حالة للتشخيص. */
    fun statusLine(blockedCount: Int): String =
        if (blockedCount == 0) "الخصوصية: لا محاولات اتصال خارجية مسجلة"
        else "الخصوصية: رُفضت " + blockedCount + " محاولة اتصال خارجية"

    private fun extractHost(url: String): String? {
        val afterScheme = url.substringAfter("://", missingDelimiterValue = "")
        if (afterScheme.isEmpty()) return null
        return afterScheme.substringBefore('/').substringBefore(':').takeIf { it.isNotBlank() }
    }
}
