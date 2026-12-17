package com.veio.companion.data

/**
 * ميزانية إعادة محاولة (نموذج): رصيد رموز لكل نافذة زمنية،
 * استهلاك عند كل إعادة، تجديد دوري، وحجب عند النفاد.
 */
class RetryBudgetModel(
    private val capacity: Int = 10,
    private val refillPerWindow: Int = 2,
    private val windowMs: Long = 60_000
) {
    init {
        require(capacity in 1..100) { "السعة 1..100" }
        require(refillPerWindow in 1..capacity) { "التجديد ≤ السعة" }
        require(windowMs in 1_000..600_000) { "النافذة 1ث..10د" }
    }

    private var tokens = capacity
    private var windowStart = 0L

    private fun syncWindows(nowMs: Long) {
        if (nowMs > windowStart) {
            val passed = (nowMs - windowStart) / windowMs
            if (passed > 0) {
                windowStart += passed * windowMs
                val refill = (passed * refillPerWindow).toInt().coerceAtMost(capacity)
                repeat(refill) { if (tokens < capacity) tokens += 1 }
            }
        }
    }

    /** هل يمكن إعادة محاولة الآن؟ تستهلك رمزًا. */
    fun tryConsume(nowMs: Long): Boolean {
        syncWindows(nowMs)
        if (tokens <= 0) return false
        tokens -= 1
        return true
    }

    fun available(nowMs: Long): Int {
        syncWindows(nowMs)
        return tokens
    }

    fun capacityValue(): Int = capacity

    fun refillPerWindowValue(): Int = refillPerWindow

    /** تجديد يدوي إداري (بعد إصلاح مشكلة). */
    fun adminRefill(n: Int): Int {
        tokens = minOf(capacity, tokens + n.coerceAtLeast(0))
        return tokens
    }
}
