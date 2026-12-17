package com.veio.companion.data

/**
 * تفضيلات الإشعارات لكل مصدر (نظام #21).
 *
 * الإشعارات العامة (PushNotificationGate) تمر من هنا أولًا: المستخدم قد
 * يريد إشعارات الدراسة ويصمت عن بقية المصادر. المصادر مغلقة (قائمة
 * ثابتة) وتفضيل كل مصدر مستقل، والكل معطول إذا أطفأ المستخدم الإشعارات
 * العامة (البوابة الأم هي الحكم النهائي).
 *
 * الخصوصية: لا نصوص إشعارات ولا محتوى هنا — مجرد مفاتيح مصادر.
 */
class NotificationPreferences private constructor(
    private val enabledBySource: Map<String, Boolean>
) {
    companion object {
        const val SOURCE_STUDY = "study"
        const val SOURCE_MEMORY = "memory"
        const val SOURCE_SYSTEM = "system"
        const val SOURCE_CALENDAR = "calendar"

        val SOURCES: Set<String> = setOf(SOURCE_STUDY, SOURCE_MEMORY, SOURCE_SYSTEM, SOURCE_CALENDAR)

        /** الافتراضي: الدراسة والتقويم مفعّلان، النظام والذاكرة صامتان. */
        fun defaults(): NotificationPreferences = NotificationPreferences(
            mapOf(
                SOURCE_STUDY to true,
                SOURCE_MEMORY to false,
                SOURCE_SYSTEM to false,
                SOURCE_CALENDAR to true
            )
        )

        /** قراءة متسامحة من التخزين: مصدر فاسد → افتراضي. */
        fun fromMap(raw: Map<String, *>): NotificationPreferences {
            val d = defaults()
            val merged = HashMap<String, Boolean>()
            for (source in SOURCES) {
                val stored = raw[source]
                merged[source] = (stored as? Boolean) ?: d.enabledBySource.getValue(source)
            }
            return NotificationPreferences(merged)
        }
    }

    /** هل المصدر مسموح؟ (الإجابة النهائية تبقى عند البوابة الأم). */
    fun allowed(source: String): Boolean {
        require(source in SOURCES) { "مصدر غير معروف: " + source }
        return enabledBySource.getValue(source)
    }

    fun withSource(source: String, enabled: Boolean): NotificationPreferences {
        require(source in SOURCES) { "مصدر غير معروف: " + source }
        val next = HashMap(enabledBySource)
        next[source] = enabled
        return NotificationPreferences(next)
    }

    /** تعطيل كل شيء دفعة واحدة (زر "اسكت كله"). */
    fun allOff(): NotificationPreferences = NotificationPreferences(SOURCES.associateWith { false })

    /** تفعيل المصادر الافتراضية فقط (إعادة الضبط). */
    fun reset(): NotificationPreferences = defaults()

    @Synchronized
    fun toMap(): Map<String, Boolean> = HashMap(enabledBySource)

    /** عدد المصادر المفعلة (لعرض ملخص في الإعدادات). */
    fun enabledCount(): Int = enabledBySource.values.count { it }
}
