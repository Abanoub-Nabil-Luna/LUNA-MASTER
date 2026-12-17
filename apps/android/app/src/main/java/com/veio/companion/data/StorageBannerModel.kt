package com.veio.companion.data

/**
 * شريط تحذير التخزين داخل التطبيق: من قراءة قرص ممررة
 * (نسبة مستعملة ومساحة حرة) يعرض مستوى ومقترحًا، مع تقييد
 * التكرار. مغلق — القراءة الفعلية في طبقة النظام.
 */
class StorageBannerModel(
    private val warnPercent: Int = 85,
    private val criticalPercent: Int = 95
) {
    init {
        require(0 < warnPercent && warnPercent < criticalPercent && criticalPercent <= 100) {
            "عتبات متزايدة"
        }
    }

    enum class Level { OK, WARN, CRITICAL }

    private var lastShownLevel: Level? = null

    /** المستوى من نسبة الاستخدام. */
    fun level(usedPercent: Int): Level {
        require(usedPercent in 0..100) { "نسبة بين 0 و100" }
        return when {
            usedPercent >= criticalPercent -> Level.CRITICAL
            usedPercent >= warnPercent -> Level.WARN
            else -> Level.OK
        }
    }

    /** هل يُعرض الشريط الآن؟ (تغير مستوى فقط) */
    fun shouldShow(usedPercent: Int): Boolean {
        val l = level(usedPercent)
        if (l == Level.OK) {
            lastShownLevel = null
            return false
        }
        if (l != lastShownLevel) {
            lastShownLevel = l
            return true
        }
        return false
    }

    /** نص الشريط حسب المستوى. */
    fun text(usedPercent: Int): String = when (level(usedPercent)) {
        Level.OK -> ""
        Level.WARN -> "مساحة التخزين تنخفض — راجع المرفقات"
        Level.CRITICAL -> "التخزين ممتلئ تقريبًا — نظّف الآن"
    }

    /** اقتراح التنظيف: مرفقات أقدم من N يومًا. */
    fun cleanupSuggestion(oldestAttachmentDays: Int): String? {
        require(oldestAttachmentDays >= 0) { "أيام غير سالبة" }
        return if (oldestAttachmentDays >= 30)
            "مرفقات أقدم من " + oldestAttachmentDays + " يومًا قابلة للحذف"
        else null
    }
}
