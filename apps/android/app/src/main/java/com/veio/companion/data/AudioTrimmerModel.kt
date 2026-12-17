package com.veio.companion.data

/**
 * قاطع صوتي (نموذج): تحديد نطاق قص داخل مدة، تحقق
 * من الحدود، طول أدنى، ونتيجة قص صافية بلا تعديل أصل.
 */
class AudioTrimmerModel(private val totalMs: Long) {
    init { require(totalMs in 100..3_600_000) { "المدة 0.1ث..1س" } }

    private val minKeepMs = 500L

    /** قص نطاق [startMs, endMs) بتحقق كامل. */
    fun trim(startMs: Long, endMs: Long): Pair<Long, Long>? {
        if (startMs < 0 || endMs > totalMs) return null
        if (endMs - startMs < minKeepMs) return null
        return Pair(startMs, endMs)
    }

    /** قص البداية والنهاية معًا (هوامش). */
    fun trimEdges(leadMs: Long, tailMs: Long): Pair<Long, Long>? =
        trim(leadMs, totalMs - tailMs)

    /** مدة النطاق بعد القص. */
    fun durationOf(range: Pair<Long, Long>): Long = range.second - range.first

    /** نسبة المتبقي من الأصل 0..100. */
    fun keptPercent(range: Pair<Long, Long>): Int =
        ((durationOf(range) * 100) / totalMs).toInt()

    fun totalMs(): Long = totalMs
}
