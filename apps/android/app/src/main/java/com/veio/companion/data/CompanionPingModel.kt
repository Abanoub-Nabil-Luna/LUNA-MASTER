package com.veio.companion.data

/**
 * نبض اتصال محلي (نموذج): إرسال ping كل فترة، حساب زمن
 * الاستجابة، عدّ فشل متتالٍ، وحالة اتصال بعتبة.
 */
class CompanionPingModel(private val intervalMs: Long = 10_000L) {
    init { require(intervalMs in 1_000..300_000) }

    enum class Health { HEALTHY, DEGRADED, DOWN }

    private var lastSent = 0L
    private var lastRttMs = 0L
    private var consecutiveFailures = 0
    private val maxSamples = 10
    private val samples = ArrayDeque<Long>()

    /** هل حان وقت نبضة جديدة؟ */
    fun due(nowMs: Long): Boolean = nowMs - lastSent >= intervalMs

    fun recordSuccess(nowMs: Long, rttMs: Long): Boolean {
        if (rttMs < 0) return false
        lastSent = nowMs
        lastRttMs = rttMs
        consecutiveFailures = 0
        if (samples.size >= maxSamples) samples.removeFirst()
        samples.addLast(rttMs)
        return true
    }

    fun recordFailure(nowMs: Long) {
        lastSent = nowMs
        consecutiveFailures += 1
    }

    fun failures(): Int = consecutiveFailures

    /** حالة الاتصال: سليم ≤1 فشل، متدهور ≤3، متوقف بعده. */
    fun health(): Health = when {
        consecutiveFailures <= 1 -> Health.HEALTHY
        consecutiveFailures <= 3 -> Health.DEGRADED
        else -> Health.DOWN
    }

    /** متوسط زمن استجابة آخر العينات (0 بلا عينات). */
    fun avgRttMs(): Long =
        if (samples.isEmpty()) 0 else samples.sum() / samples.size

    fun lastRtt(): Long = lastRttMs
}
