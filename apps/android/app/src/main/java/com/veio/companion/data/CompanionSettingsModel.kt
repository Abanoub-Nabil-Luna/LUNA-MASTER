package com.veio.companion.data

/**
 * نموذج إعدادات الرفيق (نظام #21).
 *
 * بند التدقيق: "إشعارات Push اختيارية بإذن المستخدم". هذا النموذج هو
 * مصدر الحقيقة عن موافقة المستخدم على الجهاز: الإشعارات معطلة افتراضيًا
 * ولا يرفعها أي مسار آخر، والتفعيل مسؤولية شاشة الإعدادات التي تستدعي
 * setNotificationsEnabled(true) صراحة.
 *
 * الخصوصية: لا شيء هنا يخرج من الجهاز — القيم تُحفظ عبر toMap/fromMap
 * في مخزن التفضيلات المحلي للتطبيق فقط، والقراءة المتسامحة (fromMap)
 * تعالج أي قيمة فاسدة بأمانة: تعود للافتراضي ولا تُسقط العملية.
 */
data class CompanionSettingsModel private constructor(
    val notificationsEnabled: Boolean,
    val quietHoursEnabled: Boolean,
    val quietStartHour: Int,
    val quietEndHour: Int,
    val dataLimitMb: Int,
    val lowDataMode: Boolean,
    val autoUploadAttachments: Boolean,
    val voiceAutoSend: Boolean
) {
    /** قيم افتراضية آمنة: كل شيء مقفول إلا الأساسيات. */
    companion object {
        const val DEFAULT_DATA_LIMIT_MB = 200
        const val MIN_DATA_LIMIT_MB = 20
        const val MAX_DATA_LIMIT_MB = 2048

        fun defaults(): CompanionSettingsModel = CompanionSettingsModel(
            notificationsEnabled = false,
            quietHoursEnabled = false,
            quietStartHour = 23,
            quietEndHour = 7,
            dataLimitMb = DEFAULT_DATA_LIMIT_MB,
            lowDataMode = false,
            autoUploadAttachments = false,
            voiceAutoSend = false
        )

        /**
         * قراءة متسامحة من مخزن التفضيلات: قيمة فاسدة → افتراضي صامت.
         * لا استثناءات إطلاقًا (الإعدادات التالفة لا تعطل الإطلاق).
         */
        fun fromMap(raw: Map<String, *>): CompanionSettingsModel {
            val d = defaults()
            fun bool(key: String, current: Boolean): Boolean =
                (raw[key] as? Boolean) ?: current
            fun int(key: String, current: Int): Int =
                (raw[key] as? Int) ?: ((raw[key] as? Number)?.toInt()) ?: current
            val start = int("quietStartHour", d.quietStartHour).let { if (it in 0..23) it else d.quietStartHour }
            val end = int("quietEndHour", d.quietEndHour).let { if (it in 0..23) it else d.quietEndHour }
            val limit = int("dataLimitMb", d.dataLimitMb).let {
                if (it in MIN_DATA_LIMIT_MB..MAX_DATA_LIMIT_MB) it else d.dataLimitMb
            }
            return CompanionSettingsModel(
                notificationsEnabled = bool("notificationsEnabled", d.notificationsEnabled),
                quietHoursEnabled = bool("quietHoursEnabled", d.quietHoursEnabled),
                quietStartHour = start,
                quietEndHour = end,
                dataLimitMb = limit,
                lowDataMode = bool("lowDataMode", d.lowDataMode),
                autoUploadAttachments = bool("autoUploadAttachments", d.autoUploadAttachments),
                voiceAutoSend = bool("voiceAutoSend", d.voiceAutoSend)
            )
        }
    }

    /** هل الإشعارات مسموحة الآن وفق ساعات الهدوء (ساعة محلية ممررة)؟ */
    fun notificationsAllowedAt(hourOfDayLocal: Int): Boolean {
        if (!notificationsEnabled) return false
        if (!quietHoursEnabled) return true
        val inWrap = quietStartHour > quietEndHour
        val inQuiet = if (inWrap) {
            hourOfDayLocal >= quietStartHour || hourOfDayLocal < quietEndHour
        } else {
            hourOfDayLocal in quietStartHour until quietEndHour
        }
        return !inQuiet
    }

    /**
     * نسخة معدلة بقيمة واحدة. التفعيل الأول للإشعارات يتطلب موافقة صريحة:
     * تمرير acknowledged=true يوثق أن واجهة المستخدم أظهرت الشرح.
     */
    fun withNotificationsEnabled(enabled: Boolean, acknowledged: Boolean = false): CompanionSettingsModel {
        if (enabled && !acknowledged) {
            throw IllegalStateException("تفعيل الإشعارات يتطلب موافقة موثقة من المستخدم.")
        }
        return copy(notificationsEnabled = enabled)
    }

    fun withQuietHours(enabled: Boolean, startHour: Int, endHour: Int): CompanionSettingsModel {
        if (startHour !in 0..23 || endHour !in 0..23) {
            throw IllegalArgumentException("ساعات الهدوء بين 0 و 23.")
        }
        return copy(quietHoursEnabled = enabled, quietStartHour = startHour, quietEndHour = endHour)
    }

    fun withDataLimit(mb: Int): CompanionSettingsModel {
        if (mb !in MIN_DATA_LIMIT_MB..MAX_DATA_LIMIT_MB) {
            throw IllegalArgumentException("حد البيانات بين " + MIN_DATA_LIMIT_MB + " و " + MAX_DATA_LIMIT_MB + " ميجابايت.")
        }
        return copy(dataLimitMb = mb)
    }

    fun withLowDataMode(enabled: Boolean): CompanionSettingsModel = copy(lowDataMode = enabled)

    fun withAutoUploadAttachments(enabled: Boolean): CompanionSettingsModel = copy(autoUploadAttachments = enabled)

    fun withVoiceAutoSend(enabled: Boolean): CompanionSettingsModel = copy(voiceAutoSend = enabled)

    /** تصدير للتخزين المحلي (مفاتيح ثابتة لا تتغير). */
    fun toMap(): Map<String, Any> = mapOf(
        "notificationsEnabled" to notificationsEnabled,
        "quietHoursEnabled" to quietHoursEnabled,
        "quietStartHour" to quietStartHour,
        "quietEndHour" to quietEndHour,
        "dataLimitMb" to dataLimitMb,
        "lowDataMode" to lowDataMode,
        "autoUploadAttachments" to autoUploadAttachments,
        "voiceAutoSend" to voiceAutoSend
    )
}
