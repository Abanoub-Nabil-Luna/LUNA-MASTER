package com.veio.companion.data

/**
 * إدخال كود الإقران (نظام #21).
 *
 * الكود يعرضه الخادم لأصحابه (أبجدية ABCDEFGHJKLMNPQRSTUVWXYZ23456789
 * بستة أحرف — بلا I/1/O/0). هذا الصف يدير تجربة الإدخال: تطبيع الإدخال
 * (حروف كبيرة، حذف الفواصل)، تحقق حرفًا حرفًا، وعدّاد محاولات فاشلة
 * بقفل مؤقت (3 فشل → 30 ثانية هدوء) لمنع تخمين الرموز على العميل أيضًا،
 * ونجاح واحد لكل كود (لا إعادة استخدام).
 *
 * الشبكة ليست هنا: عند نجاح التحقق تستدعي طبقة الشاشة مسار الإقران
 * الحقيقي. لا يخزن هذا الصف أي كود بعد النجاح.
 */
class PairingCodeEntry(
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    companion object {
        const val CODE_LENGTH = 6
        const val ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        const val MAX_FAILURES = 3
        const val COOLDOWN_MS = 30_000L

        private val VALID_CHARS = ALPHABET.toSet()

        /** تطبيع إدخال المستخدم: أحرف كبيرة، حذف الفواصل والمسافات. */
        fun normalize(raw: String): String =
            raw.uppercase().replace(Regex("[^A-Z0-9]"), "")

        /** تحقق ثابت: طول وحروف أبجدية الخادم فقط. */
        fun isValidNormalized(code: String): Boolean =
            code.length == CODE_LENGTH && code.all { it in VALID_CHARS }
    }

    private var failures = 0
    private var lockedUntilMs = 0L
    private var consumedCode: String? = null

    /** حالة القفل الحالية للمستخدم. */
    data class LockState(val locked: Boolean, val remainingMs: Long, val failures: Int)

    @Synchronized
    fun lockState(): LockState {
        val now = clock()
        val remaining = lockedUntilMs - now
        return LockState(remaining > 0, remaining.coerceAtLeast(0), failures)
    }

    /**
     * محاولة تقديم كود: يعيد null إذا القفل فعّال أو الإدخال فاسد
     * (مع عدّ الفشل)، ويعيد الكود المطبّع إذا نجح التحقق.
     */
    @Synchronized
    fun submit(raw: String): String? {
        val now = clock()
        if (lockedUntilMs > now) return null
        val normalized = normalize(raw)
        if (!isValidNormalized(normalized)) {
            failures++
            if (failures >= MAX_FAILURES) {
                lockedUntilMs = now + COOLDOWN_MS
                failures = 0
            }
            return null
        }
        if (normalized == consumedCode) return null
        failures = 0
        return normalized
    }

    /** يجب أن يستدعيه مربط الشاشة بعد نجاح الإقران الفعلي على الخادم. */
    @Synchronized
    fun markConsumed(code: String) {
        consumedCode = normalize(code)
    }

    /** إعادة ضبط بعد فترة طويلة أو تغيير جهاز. */
    @Synchronized
    fun reset() {
        failures = 0
        lockedUntilMs = 0L
        consumedCode = null
    }
}
