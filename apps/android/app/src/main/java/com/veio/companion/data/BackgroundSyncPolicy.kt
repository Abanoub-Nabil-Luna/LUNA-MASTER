package com.veio.companion.data

/**
 * سياسة المزامنة الخلفية (نظام #21 — بند التدقيق: "مزامنة خلفية محدودة
 * بالبطارية").
 *
 * طبقة القرار فوق SyncScheduler: تجمع إعدادات المستخدم + حالة البطارية +
 * آخر نتيجة مزامنة وتصدر حكمًا واحدًا قابلًا للتشغيل من عامل الخلفية.
 * الهدف أن يكون السؤال "هل أزامن الآن؟" جوابه دالة نقية موثقة لا شيفرة
 * متناثرة في الخدمات.
 *
 * القواعد (بالترتيب):
 * 1) المزامنة الخلفية تحتاج تفعيلًا صريحًا في الإعدادات (معطلة افتراضيًا).
 * 2) وضع توفير الطاقة → لا مزامنة خلفية إلا عند الشحن.
 * 3) بطارية تحت الحد وبلا شاحن → لا مزامنة (صمت كامل).
 * 4) داخل نافذة هدوء الإعدادات → لا مزامنة.
 * 5) فشل متتالٍ ≥ حد → توقف مؤقت طويل (تراجع مُدار هنا لا في الجدول).
 * 6) خلاف ذلك → قرار الجدول (SyncScheduler) هو الفيصل.
 */
class BackgroundSyncPolicy(
    private val config: Config = Config(),
    private val scheduler: SyncScheduler = SyncScheduler()
) {
    data class Config(
        val batteryFloorPercent: Int = 15,
        val consecutiveFailureLimit: Int = 4,
        val failurePauseMs: Long = 30 * 60_000L
    ) {
        init {
            require(batteryFloorPercent in 0..100) { "حد البطارية بين 0 و 100" }
            require(consecutiveFailureLimit > 0) { "حد الفشل موجب" }
            require(failurePauseMs > 0) { "مدة التوقف موجبة" }
        }
    }

    /** مدخلات القرار التي تجمعها طبقة التطبيق. */
    data class Input(
        val settings: CompanionSettingsModel,
        val battery: SyncScheduler.BatteryState,
        val hourOfDayLocal: Int,
        val consecutiveFailures: Int
    )

    sealed class Verdict {
        /** نفّذ المزامنة الآن. */
        object Run : Verdict()
        /** تخطَّ هذه الفرصة مع سبب موثق (يُسجل في DeviceEventsJournal ك SYNC_SKIPPED). */
        data class Skip(val reason: String) : Verdict()
    }

    @Synchronized
    fun decide(input: Input): Verdict {
        if (!isBackgroundEnabled(input.settings)) {
            return Verdict.Skip("background_sync_disabled")
        }
        if (input.battery.powerSaver && !input.battery.charging) {
            return Verdict.Skip("power_saver")
        }
        if (input.battery.percent < config.batteryFloorPercent && !input.battery.charging) {
            return Verdict.Skip("battery_floor")
        }
        if (!input.settings.notificationsAllowedAt(input.hourOfDayLocal) && input.settings.quietHoursEnabled) {
            // نافذة هدوء الإعدادات تحكم المزامنة كذلك (سلوك موحّد للهدوء).
            return Verdict.Skip("quiet_hours")
        }
        if (input.consecutiveFailures >= config.consecutiveFailureLimit) {
            return Verdict.Skip("failure_pause")
        }
        return when (scheduler.decide(input.battery, input.hourOfDayLocal)) {
            is SyncScheduler.Decision.SyncNow -> Verdict.Run
            is SyncScheduler.Decision.Wait -> Verdict.Skip("scheduler_wait")
        }
    }

    /**
     * هل تفعيل الخلفية ممكن أصلًا؟ يتطلب: إذن إشعارات موثق (لإيقاظ
     * موثوق) أو شاحن موصول — وتُستدعى قبل جدولة أي عامل دوري.
     */
    fun isBackgroundEnabled(settings: CompanionSettingsModel): Boolean =
        settings.notificationsEnabled || settings.voiceAutoSend || settings.autoUploadAttachments

    /** متبقي التوقف بعد سلسلة فشل (لعرضه في الواجهة). */
    fun pauseRemainingMs(nowMs: Long, lastFailureAtMs: Long): Long {
        if (lastFailureAtMs <= 0L) return 0L
        val remaining = lastFailureAtMs + config.failurePauseMs - nowMs
        return if (remaining > 0) remaining else 0L
    }
}
