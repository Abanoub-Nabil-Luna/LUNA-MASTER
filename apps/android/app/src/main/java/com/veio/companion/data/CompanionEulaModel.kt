package com.veio.companion.data

/**
 * نموذج اتفاقية الاستخدام للرفيق: إصدارات الاتفاقية، قبول
 * صريح يُسجَّل بالإصدار والزمن، وإجبار إعادة القبول عند تغير
 * الإصدار. لا قبول ضمني أبدًا.
 */
class CompanionEulaModel(
    private val currentVersion: Int = 2
) {
    data class Acceptance(val version: Int, var acceptedAtMs: Long)

    var lastAcceptance: Acceptance? = null
        private set

    /** يجب عرض الاتفاقية؟ (بلا قبول سابق أو إصدار أقدم). */
    fun needsConsent(nowMs: Long): Boolean {
        val a = lastAcceptance ?: return true
        return a.version < currentVersion
    }

    /** قبول صريح فقط: يرفض قبول إصدار أقدم من الحالي. */
    fun accept(version: Int, atMs: Long): Boolean {
        if (version != currentVersion) return false
        lastAcceptance = Acceptance(version, atMs)
        return true
    }

    fun revoke() { lastAcceptance = null }

    fun versionAccepted(): Int = lastAcceptance?.version ?: 0

    /** ملخص نصي للتسجيل في التشخيص المحلي. */
    fun summary(): String {
        val a = lastAcceptance
        return if (a == null) "الاتفاقية v" + currentVersion + ": غير مقبولة"
        else "الاتفاقية v" + a.version + ": مقبولة عند " + a.acceptedAtMs
    }
}
