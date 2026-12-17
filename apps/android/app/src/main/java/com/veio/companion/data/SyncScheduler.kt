package com.veio.companion.data

/**
 * مجدول المزامنة الخلفية المحدود بالبطارية (نظام #21 — بند التدقيق:
 * "مزامنة خلفية محدودة بالبطارية").
 *
 * الفكرة: رفيق Android لا يزامن الخادم المحلي كل دقيقة أبدًا. الفترة
 * تتكيف مع حالة الجهاز التي يمررها النظام (نسبة البطارية، شاحن موصول،
 * وضع توفير الطاقة) مع نافذة صمت ليلية اختيارية وتراجع أُسّي عند الفشل
 * وjitter محقون (بلا Math.random داخلية — يُمرر المصدر للاختبار).
 *
 * لا Android APIs هنا إطلاقًا: الحالة (BatteryState) تُبنى في طبقة
 * التطبيق من BatteryManager الحقيقي، وهذا المجدول نقي JVM قابل للاختبار.
 *
 * أمان/خصوصية: القرار محلي بالكامل — لا يرسل شيئًا ولا يقرأ شيئًا.
 */
class SyncScheduler(
    private val config: Config = Config(),
    private val clock: () -> Long = { System.currentTimeMillis() },
    private val jitter: () -> Long = { 0L }
) {
    data class Config(
        /** الفترة الأساسية عند بطارية صحية وشاحن موصول (ملي ثانية). */
        val baseIntervalMs: Long = 5 * 60_000L,
        /** أقصى فترة بعد تراجع متكرر. */
        val maxIntervalMs: Long = 60 * 60_000L,
        /** مضاعف التراجع عند فشل مزامنة. */
        val backoffFactor: Double = 2.0,
        /** نصف مدة نافذة الصمت الليلي حول منتصف الليل المحلي (ملي ثانية). */
        val quietHalfWindowMs: Long = 3 * 60 * 60_000L,
        /** حد البطارية الذي تحت الفترات تطول. */
        val lowBatteryPercent: Int = 20,
        /** مضاعف الفترة عند بطارية منخفضة بلا شاحن. */
        val lowBatteryMultiplier: Double = 3.0,
        /** مضاعف الفترة في وضع توفير الطاقة. */
        val saverMultiplier: Double = 4.0,
        /** هل تُوقف المزامنة كليًا في نافذة الصمت؟ */
        val skipQuietWindow: Boolean = true,
        /** أقصى jitter نسبي (كسر من الفترة). */
        val jitterRatio: Double = 0.1
    ) {
        init {
            require(baseIntervalMs > 0) { "الفترة الأساسية يجب أن تكون موجبة" }
            require(maxIntervalMs >= baseIntervalMs) { "أقصى فترة لا تقل عن الأساسية" }
            require(backoffFactor >= 1.0) { "مضاعف التراجع لا يقل عن 1" }
            require(quietHalfWindowMs >= 0) { "نصف نافذة الصمت لا يكون سالبًا" }
            require(lowBatteryPercent in 0..100) { "حد البطارية بين 0 و 100" }
            require(lowBatteryMultiplier >= 1.0 && saverMultiplier >= 1.0) { "مضاعفات البطارية لا تقل عن 1" }
            require(jitterRatio in 0.0..0.5) { "نسبة jitter بين 0 و 0.5" }
        }
    }

    /** حالة بطارية مجردة يبنيها التطبيق من نظام التشغيل. */
    data class BatteryState(
        val percent: Int,
        val charging: Boolean,
        val powerSaver: Boolean
    ) {
        init {
            require(percent in 0..100) { "نسبة البطارية بين 0 و 100" }
        }

        companion object {
            val HEALTHY = BatteryState(80, true, false)
            val ON_BATTERY = BatteryState(60, false, false)
            val LOW = BatteryState(15, false, false)
            val SAVER = BatteryState(50, false, true)
        }
    }

    /** قرار المزامنة التالية. */
    sealed class Decision {
        /** زامن الآن، والفترة المقترحة للمزامنة التالية بعدها. */
        data class SyncNow(val nextIntervalMs: Long) : Decision()
        /** لا تزامن الآن (نافذة صمت/خنق) — انتظر المدة المعطاة ثم أعد السؤال. */
        data class Wait(val untilMs: Long, val reason: Reason) : Decision()

        enum class Reason { QUIET_WINDOW, BACKOFF }
    }

    private var nextAllowedMs: Long = 0L
    private var currentIntervalMs: Long = config.baseIntervalMs

    /**
     * هل حان وقت مزامنة؟ يُستدعى من عامل الخلفية عند كل استيقاظ.
     * hourOfDayLocal: ساعة التوقيت المحلي 0..23 (يُمرر لتفادي الاعتماد على
     * تقويم النظام داخل هذا الصف).
     */
    @Synchronized
    fun decide(battery: BatteryState, hourOfDayLocal: Int): Decision {
        val now = clock()
        if (config.skipQuietWindow && inQuietWindow(hourOfDayLocal)) {
            return Decision.Wait(untilMs = now + quietGapMs(hourOfDayLocal), reason = Decision.Reason.QUIET_WINDOW)
        }
        if (now < nextAllowedMs) {
            return Decision.Wait(untilMs = nextAllowedMs, reason = Decision.Reason.BACKOFF)
        }
        return Decision.SyncNow(nextIntervalMs = effectiveInterval(battery))
    }

    /** يجب أن يُستدعى بعد نجاح مزامنة — يعيد الفترة الأساسية متكيفة مع البطارية. */
    @Synchronized
    fun onSyncSuccess(battery: BatteryState) {
        currentIntervalMs = effectiveInterval(battery)
        nextAllowedMs = clock() + withJitter(currentIntervalMs)
    }

    /** يجب أن يُستدعى بعد فشل مزامنة — تراجع أُسّي بحد أقصى. */
    @Synchronized
    fun onSyncFailure() {
        val next = (currentIntervalMs * config.backoffFactor).toLong().coerceAtMost(config.maxIntervalMs)
        currentIntervalMs = next
        nextAllowedMs = clock() + withJitter(next)
    }

    /** إعادة الضبط اليدوي (مثلاً بعد إقران جهاز جديد). */
    @Synchronized
    fun reset() {
        currentIntervalMs = config.baseIntervalMs
        nextAllowedMs = 0L
    }

    /** الفترة الحالية الفعالة لأغراض العرض والتشخيص. */
    @Synchronized
    fun currentInterval(battery: BatteryState): Long = effectiveInterval(battery)

    // ---------- الداخلية ----------

    private fun effectiveInterval(battery: BatteryState): Long {
        var interval = config.baseIntervalMs
        if (!battery.charging && battery.percent <= config.lowBatteryPercent) {
            interval = (interval * config.lowBatteryMultiplier).toLong()
        }
        if (battery.powerSaver) {
            interval = (interval * config.saverMultiplier).toLong()
        }
        return interval.coerceAtMost(config.maxIntervalMs)
    }

    private fun withJitter(interval: Long): Long {
        if (config.jitterRatio <= 0.0) return interval
        val spread = (interval * config.jitterRatio).toLong()
        if (spread <= 0L) return interval
        val raw = jitter()
        return interval + (raw % (spread + 1))
    }

    private fun inQuietWindow(hourOfDayLocal: Int): Boolean {
        if (config.quietHalfWindowMs <= 0L) return false
        // نافذة الصمت حول منتصف الليل المحلي: تداخل مع الساعات الأخيرة والأولى.
        val halfHours = config.quietHalfWindowMs / (60 * 60_000L)
        val nearMidnight = hourOfDayLocal >= (24 - halfHours) || hourOfDayLocal < halfHours
        return nearMidnight
    }

    private fun quietGapMs(hourOfDayLocal: Int): Long {
        // كم تبقى حتى خروج النافذة (تقريب ساعي كافٍ لعامل خلفية يستيقظ دوريًا).
        val halfHours = (config.quietHalfWindowMs / (60 * 60_000L)).coerceAtLeast(1)
        val endHour = halfHours % 24
        var gap = endHour - hourOfDayLocal
        while (gap <= 0) gap += 24
        return gap * 60 * 60_000L
    }
}
