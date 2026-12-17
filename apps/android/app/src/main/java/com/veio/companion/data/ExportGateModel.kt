package com.veio.companion.data

/**
 * بوابة تصدير محلية (نموذج): قوائم بيانات مسموح تصديرها
 * محليًا، حجب الأنواع الحساسة، طابع موافقة مستخدم إلزامي،
 * وحد حجم تصدير يومي. لا يلمس شبكة إطلاقًا.
 */
class ExportGateModel {
    enum class DataType { MESSAGES, ATTACHMENTS_META, DIAGNOSTICS, CREDENTIALS }

    private val exportable = mapOf(
        DataType.MESSAGES to true,
        DataType.ATTACHMENTS_META to true,
        DataType.DIAGNOSTICS to true,
        DataType.CREDENTIALS to false // حساس: ممنوع دائمًا
    )

    private var dailyExportedBytes = 0L
    private val dailyLimitBytes = 100L * 1024 * 1024

    fun isExportable(type: DataType): Boolean = exportable[type] == true

    /** طابع موافقة: يجب أن يأتي من ضغطة مستخدم فعلية. */
    fun consentToken(type: DataType, userPressedOk: Boolean, tsMs: Long): Long? {
        if (!userPressedOk) return null
        if (!isExportable(type)) return null
        return tsMs
    }

    /** حجز حصة تصدير؛ يرفض إذا تجاوزت الحد اليومي. */
    fun reserveBytes(bytes: Long): Boolean {
        if (bytes <= 0) return false
        if (dailyExportedBytes + bytes > dailyLimitBytes) return false
        dailyExportedBytes += bytes
        return true
    }

    fun remainingToday(): Long = dailyLimitBytes - dailyExportedBytes

    fun resetDaily() { dailyExportedBytes = 0 }

    /** سبب رفض عربي للواجهة. */
    fun rejectReason(type: DataType, bytes: Long): String? {
        if (!isExportable(type)) return "نوع البيانات هذا حساس وممنوع تصديره"
        if (bytes > dailyLimitBytes) return "الحجم أكبر من حد اليوم كامل"
        if (dailyExportedBytes + bytes > dailyLimitBytes) return "تجاوزت حصة اليوم المتبقية"
        return null
    }
}
