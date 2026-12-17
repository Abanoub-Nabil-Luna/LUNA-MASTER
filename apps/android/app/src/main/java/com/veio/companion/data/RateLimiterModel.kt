package com.veio.companion.data

/**
 * محدد معدل بنافذة منزلقة (نموذج محلي): أقصى N حدثًا في
 * نافذة مللي ثانية، لكل مفتاح، مع تقليم تلقائي للطوابع القديمة.
 */
class RateLimiterModel(private val maxEvents: Int, private val windowMs: Long) {
    init {
        require(maxEvents in 1..1000) { "أقصى أحداث 1..1000" }
        require(windowMs in 100..3_600_000) { "النافذة 100ms..1h" }
    }

    private val buckets = mutableMapOf<String, ArrayDeque<Long>>()

    /** هل يُسمح بحدث الآن للمفتاح؟ إن سُمح يسجَّل. */
    fun allow(key: String, nowMs: Long): Boolean {
        if (key.isBlank()) return false
        val q = buckets.getOrPut(key) { ArrayDeque() }
        trim(q, nowMs)
        if (q.size >= maxEvents) return false
        q.addLast(nowMs)
        return true
    }

    /** كم حدثًا متاحًا الآن دون تسجيل. */
    fun available(key: String, nowMs: Long): Int {
        val q = buckets[key] ?: return maxEvents
        val copy = ArrayDeque(q)
        trim(copy, nowMs)
        return (maxEvents - copy.size).coerceAtLeast(0)
    }

    /** بعد كم مللي ثانية يتاح حدث جديد (0 إن متاح الآن). */
    fun retryAfterMs(key: String, nowMs: Long): Long {
        val q = buckets[key] ?: return 0
        trim(q, nowMs)
        if (q.size < maxEvents) return 0
        val oldest = q.first()
        return (windowMs - (nowMs - oldest)).coerceAtLeast(0)
    }

    private fun trim(q: ArrayDeque<Long>, nowMs: Long) {
        while (q.isNotEmpty() && nowMs - q.first() >= windowMs) q.removeFirst()
    }

    fun resetKey(key: String) { buckets.remove(key) }

    fun trackedKeys(): Int = buckets.size
}
