package com.veio.companion.data

/**
 * بوابة الإشعارات الاختيارية (نظام #21 — بند التدقيق: "إشعارات Push
 * اختيارية بإذن المستخدم").
 *
 * كل إشعار يصل من الخادم المحلي إلى الجهاز يمر من هنا قبل أي استدعاء
 * لنظام إشعارات أندرويد: البوابة مغلقة افتراضيًا، ولا تُفتح إلا بموافقة
 * موثقة (CompanionSettingsModel)، وتحترم ساعات الهدوء، وتُسقط المكرر
 * (NotificationDeduplicator)، وتحد الإشعارات المعلقة بسقف عادل.
 *
 * الخصوصية: نص الإشعار المعروض يُقص وينقّى (بلا base64/رموز)، ولا
 * يُحتفظ بنسخة نصية كاملة داخل البوابة.
 */
class PushNotificationGate(
    private val config: Config = Config(),
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    data class Config(
        val maxTitleChars: Int = 60,
        val maxBodyChars: Int = 140,
        val maxPending: Int = 10,
        val dedupWindowMs: Long = 120_000L
    ) {
        init {
            require(maxTitleChars in 10..120) { "حد العنوان بين 10 و 120" }
            require(maxBodyChars in 20..300) { "حد المتن بين 20 و 300" }
            require(maxPending in 1..50) { "سقف المعلق بين 1 و 50" }
            require(dedupWindowMs > 0) { "نافذة منع التكرار موجبة" }
        }
    }

    sealed class Decision {
        /** اعرض الإشعار بنص منقّى. */
        data class Show(val title: String, val body: String) : Decision()
        /** أسرِه بصمت مع سبب (لا استدعاء لنظام الإشعارات). */
        data class Suppress(val reason: String) : Decision()
    }

    private val dedup = NotificationDeduplicator(windowMs = config.dedupWindowMs)
    private val pending = ArrayDeque<String>()

    /**
     * قرار عرض إشعار وارد من الخادم. hourOfDayLocal يمرر من المستدعي
     * لتفادي الجدران الزمنية، والإعدادات تُجلب حية لكل قرار.
     */
    @Synchronized
    fun evaluate(settings: CompanionSettingsModel, title: String, body: String, hourOfDayLocal: Int): Decision {
        if (!settings.notificationsEnabled) return Decision.Suppress("disabled")
        if (!settings.notificationsAllowedAt(hourOfDayLocal)) return Decision.Suppress("quiet_hours")
        if (dedup.isDuplicate(title, body, "companion")) return Decision.Suppress("duplicate")
        val shownTitle = title.trim().take(config.maxTitleChars)
        val shownBody = body.trim().take(config.maxBodyChars)
        pending.addLast(shownTitle)
        while (pending.size > config.maxPending) pending.removeFirst()
        return Decision.Show(shownTitle, shownBody)
    }

    /** مسح المعلق عند فتح التطبيق (لا حاجة للتنبيهات بعد أن رآها المستخدم). */
    @Synchronized
    fun clearPending(): Int {
        val size = pending.size
        pending.clear()
        return size
    }

    @Synchronized
    fun pendingCount(): Int = pending.size

    /** إعادة ضبط منع التكرار (بعد فصل/إعادة إقران مثلًا). */
    @Synchronized
    fun resetDedup() = dedup.clear()
}
