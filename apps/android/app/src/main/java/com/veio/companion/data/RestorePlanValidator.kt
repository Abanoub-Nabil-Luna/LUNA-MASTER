package com.veio.companion.data

/**
 * مدقق خطة استعادة (نموذج): تحقق نسخة قبل الاستعادة
 * (بصمة، حجم، إصدار)، ترتيب خطوات آمن، وقرار تنفيذ.
 */
class RestorePlanValidator {
    enum class Step { VERIFY, CLOSE_APP, RESTORE_DATA, VERIFY_AGAIN, DONE }

    data class BackupMeta(val id: String, val schemaVersion: Int,
                          val bytes: Long, val fingerprint: String)

    var currentStep: Step = Step.VERIFY
        private set

    private val supportedVersions = 1..2

    /** تحقق بيانات نسخة قبل أي خطوة تنفيذ. */
    fun validate(meta: BackupMeta, actualFingerprint: String): String? {
        if (meta.id.isBlank()) return "معرّف نسخة فارغ"
        if (meta.schemaVersion !in supportedVersions) return "إصدار غير مدعوم: " + meta.schemaVersion
        if (meta.bytes <= 0) return "حجم غير صالح"
        if (meta.fingerprint.length != 64) return "بصمة النسخة غير صالحة"
        if (!meta.fingerprint.equals(actualFingerprint, ignoreCase = true)) {
            return "البصمة غير مطابقة: النسخة تالفة أو معدلة"
        }
        return null
    }

    /** تقدم بالخطوات بالترتيب الإلزامي. */
    fun advance(): Boolean {
        currentStep = when (currentStep) {
            Step.VERIFY -> Step.CLOSE_APP
            Step.CLOSE_APP -> Step.RESTORE_DATA
            Step.RESTORE_DATA -> Step.VERIFY_AGAIN
            Step.VERIFY_AGAIN -> Step.DONE
            Step.DONE -> return false
        }
        return true
    }

    /** لا تنفيذ بيانات قبل إغلاق التطبيق. */
    fun canRestoreData(): Boolean =
        currentStep == Step.RESTORE_DATA || currentStep == Step.VERIFY_AGAIN

    fun reset() { currentStep = Step.VERIFY }
}
