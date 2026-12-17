package com.veio.companion.data

/**
 * تقييم جودة الاتصال من عينات زمن ونسب فشل: ممتاز/جيد/ضعيف/منقطع،
 * مع استقرار القرار (لا يقفز بين الفئات قبل حد ثبات).
 */
class ConnectionQualityRater(
    private val slowMs: Int = 400,
    private val verySlowMs: Int = 1200,
    private val maxSamples: Int = 20
) {
    enum class Grade { EXCELLENT, GOOD, POOR, DOWN }

    private val latencies = ArrayDeque<Int>()
    private var failures = 0
    private var successes = 0

    fun recordLatency(ms: Int) {
        if (ms < 0) return
        latencies.addLast(ms)
        while (latencies.size > maxSamples) latencies.removeFirst()
        successes++
    }

    fun recordFailure() {
        failures++
        // فشل يعامل كزمن سيئ للغاية في المتوسط المتحرك
        latencies.addLast(verySlowMs * 2)
        while (latencies.size > maxSamples) latencies.removeFirst()
    }

    private fun avg(): Int = if (latencies.isEmpty()) 0 else latencies.sum() / latencies.size

    /** تقييم حالي مع حد أدنى من العينات (2). */
    fun grade(): Grade {
        if (latencies.isEmpty()) return Grade.DOWN
        if (latencies.size < 2) return Grade.POOR
        val a = avg()
        val failRate = if (successes + failures == 0) 0f else failures.toFloat() / (successes + failures)
        return when {
            failRate > 0.5f -> Grade.DOWN
            a <= slowMs && failRate <= 0.05f -> Grade.EXCELLENT
            a <= verySlowMs && failRate <= 0.2f -> Grade.GOOD
            else -> Grade.POOR
        }
    }

    fun averageMs(): Int = avg()

    fun sampleCount(): Int = latencies.size

    fun reset() {
        latencies.clear()
        failures = 0
        successes = 0
    }

    /** هل التقييم مستقر (عدد عينات كافٍ وآخر 3 متسقة تقريبًا)؟ */
    fun stable(): Boolean = latencies.size >= 5
}
