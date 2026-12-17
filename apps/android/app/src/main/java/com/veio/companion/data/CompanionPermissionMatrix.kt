package com.veio.companion.data

/**
 * مصفوفة أذونات الرفيق: أي وظيفة تحتاج أي إذن Android، وماذا يحدث
 * عند غيابه (تدهور وظيفي موثق أم تعطل كامل). القرار مغلق — يستخدمه
 * الإعداد الأول وشاشة التشخيص.
 */
class CompanionPermissionMatrix {

    enum class Impact { DEGRADED, BLOCKED }

    data class Requirement(
        val function: String,      // اسم وظيفي ثابت (تقني)
        val permission: String,    // إذن Android المعروف
        val impact: Impact,
        val degradeNote: String
    )

    private val matrix = listOf(
        Requirement("voice_recording", "RECORD_AUDIO", Impact.BLOCKED,
            "بدون إذن الميكروفون لا يمكن التسجيل — زر الصوت معطل"),
        Requirement("notifications_post", "POST_NOTIFICATIONS", Impact.DEGRADED,
            "بدون إذن الإشعارات يعرض التطبيق الإشعارات داخل الشاشة فقط"),
        Requirement("media_pick", "READ_MEDIA_IMAGES", Impact.DEGRADED,
            "بدون إذن الوسائط يعمل النص والصوت فقط — بلا مرفقات صور"),
        Requirement("background_sync", "SCHEDULE_EXACT_ALARM", Impact.DEGRADED,
            "بدون منبّه دقيق تكون المزامنة عند فتح التطبيق فقط")
    )

    /** كل المتطلبات. */
    fun all(): List<Requirement> = matrix

    /** متطلبات إذن معين (قد تحتاجه وظائف متعددة). */
    fun forPermission(permission: String): List<Requirement> =
        matrix.filter { it.permission == permission }

    /** حكم على وظيفة بحسب حالة الإذن. */
    data class Verdict(val usable: Boolean, val note: String)

    fun judge(function: String, permissionGranted: Boolean): Verdict {
        val req = matrix.firstOrNull { it.function == function }
            ?: return Verdict(false, "وظيفة غير معروفة في المصفوفة")
        return if (permissionGranted) Verdict(true, "الإذن ممنوح — الوظيفة كاملة")
        else Verdict(req.impact == Impact.DEGRADED, req.degradeNote)
    }

    /** ملخص عربي لشاشة الإعداد: ما المفقود وما أثره. */
    fun missingSummary(granted: Set<String>): List<String> =
        matrix.filter { it.permission !in granted }.map { it.degradeNote }

    /** هل يمكن بدء استخدام أساسي (نص فقط) بلا أي إذن؟ */
    fun minimalUsableWithoutPermissions(): Boolean = true
}
