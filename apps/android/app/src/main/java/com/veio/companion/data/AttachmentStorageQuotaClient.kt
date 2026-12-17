package com.veio.companion.data

/**
 * حصة تخزين محلية للعميل: يراقب ما استهلكه التطبيق محليًا (مرفقات
 * بانتظار الرفع، معاينات، مسودات) ويقرر متى يرفض إضافة جديدة
 * (fail-closed مع سبب عربي) ومتى يقترح تنظيفًا.
 */
class AttachmentStorageQuotaClient(
    private val totalQuotaBytes: Long = 200L * 1024 * 1024, // 200MB
    private val softWarnPercent: Int = 75
) {
    init {
        require(totalQuotaBytes > 0) { "الحصة موجبة" }
        require(softWarnPercent in 1..99) { "عتبة التحذير 1..99" }
    }

    data class Usage(
        val pendingUploadsBytes: Long = 0,
        val previewsBytes: Long = 0,
        val draftsBytes: Long = 0
    ) {
        fun total(): Long = pendingUploadsBytes + previewsBytes + draftsBytes
    }

    data class Admit(val allowed: Boolean, val reason: String)

    /** قرار قبول مرفق جديد بحجم معلوم. */
    fun admit(u: Usage, incomingBytes: Long): Admit = when {
        incomingBytes <= 0 -> Admit(false, "حجم غير صالح")
        u.total() + incomingBytes > totalQuotaBytes ->
            Admit(false, "الحصة المحلية ممتلئة (" + mb(u.total()) + "/" + mb(totalQuotaBytes) + ") — نظّف من شاشة التخزين")
        else -> Admit(true, "مساحة كافية: متبقٍ " + mb(totalQuotaBytes - u.total() - incomingBytes))
    }

    /** اقتراح تنظيف: أكبر فئة أولًا. */
    fun suggestCleanup(u: Usage): String {
        val biggest = maxOf(u.pendingUploadsBytes, u.previewsBytes, u.draftsBytes)
        return when (biggest) {
            0L -> "لا شيء للتنظيف"
            u.pendingUploadsBytes -> "أكبر استهلاك: مرفقات بانتظار الرفع — راجع الطابور"
            u.previewsBytes -> "أكبر استهلاك: معاينات — امسح كاش المعاينات"
            else -> "أكبر استهلاك: مسودات — راجع المسودات غير المرسلة"
        }
    }

    /** هل نحذر المستخدم الآن؟ */
    fun shouldWarn(u: Usage): Boolean = u.total() * 100 >= totalQuotaBytes * softWarnPercent

    /** سطر حالة عربي. */
    fun line(u: Usage): String {
        val pct = (u.total() * 100 / totalQuotaBytes).toInt()
        return "التخزين المحلي: " + pct + "% (" + mb(u.total()) + " من " + mb(totalQuotaBytes) + ")"
    }

    private fun mb(b: Long): String = (b / (1024L * 1024)).toString() + " ميجابايت"
}
