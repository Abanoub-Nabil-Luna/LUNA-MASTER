package com.veio.companion.data

import java.util.ArrayDeque

/**
 * مقياس زمن استجابة الخادم: يسجل أزمنة النجاح والفشل ويحسب متوسطًا متحركًا
 * وتقدير "جودة الاتصال" مغلق القرار. JVM خالص — الزمن محقون.
 */
class ConnectionLatencyMeter(
    private val maxSamples: Int = 20
) {
    init { require(maxSamples > 0) { "maxSamples يجب أن يكون موجبًا" } }

    private val samples = ArrayDeque<Long>()

    /** يسجل نجاحًا بزمن معلوم بالمللي ثانية (الفرق بين البدء والانتهاء محسوب عند المستدعي). */
    fun recordSuccess(latencyMs: Long) {
        require(latencyMs >= 0) { "الزمن لا يمكن أن يكون سالبًا" }
        samples.addLast(latencyMs)
        while (samples.size > maxSamples) samples.removeFirst()
    }

    /** الفشل يسجل كعينة "بلا زمن" — يعيد ضبط المتوسط فقط عند تكرار كبير. */
    fun recordFailure() {
        // الفشل لا يضيف عينة زمن لكنه يهجر أقدم عينة (يفقد ثقته تدريجيًا).
        if (samples.isNotEmpty()) samples.removeFirst()
    }

    fun averageMs(): Long? =
        if (samples.isEmpty()) null else samples.sum() / samples.size

    fun maxMs(): Long? = samples.maxOrNull()

    fun minMs(): Long? = samples.minOrNull()

    fun sampleCount(): Int = samples.size

    /** تقدير الجودة مغلق: excellent/fast/slow/degraded/unknown. */
    fun quality(): String {
        val avg = averageMs() ?: return "unknown"
        return when {
            avg <= 150 -> "excellent"
            avg <= 500 -> "fast"
            avg <= 2000 -> "slow"
            else -> "degraded"
        }
    }

    /** هل يجب أن يخفض العميل حجم الطلبات الآن؟ (جودة رديئة مرتين متتاليتين بمتوسط) */
    fun shouldShrinkPayloads(): Boolean {
        val avg = averageMs() ?: return false
        return avg > 2000 && samples.size >= maxSamples / 2
    }

    fun clear() = samples.clear()
}
