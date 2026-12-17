package com.veio.companion.data

/**
 * سياسة إعادة جدولة الرفع: عند فشل رفع يقرر متى يعيد المحاولة
 * (تراجع أسي بسقف) ومتى يستسلم نهائيًا (حد محاولات) — يعمل مع
 * RetryBudget (على مستوى النظام) لكنه يدير العنصر الواحد.
 */
class UploadReschedulePolicy(
    private val baseDelayMs: Long = 30_000,
    private val maxDelayMs: Long = 30 * 60_000,
    private val maxAttempts: Int = 8
) {
    init {
        require(baseDelayMs > 0) { "التأخير الأساسي موجب" }
        require(maxDelayMs >= baseDelayMs) { "السقف ≥ الأساس" }
        require(maxAttempts >= 1) { "محاولة واحدة على الأقل" }
    }

    enum class Action { RETRY_LATER, GIVE_UP, RETRY_NOW }

    data class Decision(val action: Action, val delayMs: Long, val reason: String)

    /** قرار بعد فشل رقم attempt (يبدأ من 1). */
    fun afterFailure(attempt: Int, networkBack: Boolean): Decision = when {
        attempt >= maxAttempts ->
            Decision(Action.GIVE_UP, 0, "استُنفدت المحاولات (" + maxAttempts + ") — العنصر يبقى بالطابور للمراجعة اليدوية")
        networkBack && attempt == 1 ->
            Decision(Action.RETRY_NOW, 0, "الشبكة عادت والفشل الأول — جرب فورًا")
        else -> {
            val delay = computeDelay(attempt)
            Decision(Action.RETRY_LATER, delay, "إعادة محاولة بعد " + humanize(delay))
        }
    }

    /** قرار بعد نجاح: صفّر التراجع. */
    fun afterSuccess(): Decision = Decision(Action.RETRY_NOW, 0, "نجاح — التراجع صفّر للمقبل")

    fun computeDelay(attempt: Int): Long {
        var d = baseDelayMs
        repeat((attempt - 1).coerceAtLeast(0)) {
            d = (d * 2).coerceAtMost(maxDelayMs)
        }
        return d
    }

    fun humanize(ms: Long): String = when {
        ms >= 3_600_000 -> (ms / 3_600_000).toString() + " ساعة"
        ms >= 60_000 -> (ms / 60_000).toString() + " دقيقة"
        else -> (ms / 1000).toString() + " ثانية"
    }
}
