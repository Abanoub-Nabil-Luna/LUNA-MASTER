package com.veio.companion.data

/**
 * سياسة إعادة إرسال محلية (نموذج): تأخير أسي بسقف، حد
 * محاولات، وجيتر حتمي من معرف العنصر (بلا عشوائية).
 */
class SendRetryPolicy(
    private val baseDelayMs: Long = 2_000,
    private val maxDelayMs: Long = 60_000,
    private val maxAttempts: Int = 5
) {
    init {
        require(baseDelayMs in 100..30_000) { "التأخير الأساسي 100ms..30s" }
        require(maxDelayMs >= baseDelayMs) { "السقف ≥ الأساسي" }
        require(maxAttempts in 1..20) { "المحاولات 1..20" }
    }

    /** تأخير المحاولة رقم n (تبدأ من 1): أسّي مع سقف. */
    fun delayFor(attempt: Int): Long {
        if (attempt !in 1..maxAttempts) return -1
        var d = baseDelayMs
        repeat(attempt - 1) {
            d = minOf(d * 2, maxDelayMs)
        }
        return d
    }

    /** جيتر حتمي 0..(التأخير/4) من بصمة معرف العنصر. */
    fun jitteredDelay(itemId: String, attempt: Int): Long {
        val base = delayFor(attempt)
        if (base <= 0) return base
        var h = 2166136261L
        for (c in itemId) h = (h xor c.code.toLong()) * 16777619L
        val jitter = (h % (base / 4 + 1))
        return base + jitter
    }

    /** هل تُمنح محاولة أخرى؟ */
    fun canRetry(attemptsSoFar: Int): Boolean = attemptsSoFar < maxAttempts

    fun maxAttempts(): Int = maxAttempts
}
