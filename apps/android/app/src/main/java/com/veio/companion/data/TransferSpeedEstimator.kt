package com.veio.companion.data

/**
 * مقدّر سرعة نقل محلي: عينات (بايت، مللي ثانية) بمتوسط
 * متحرك محصور، سرعة لحظية ومتوسطة، وزمن متبقٍ تقديري.
 */
class TransferSpeedEstimator(private val maxSamples: Int = 20) {
    init { require(maxSamples in 5..200) }

    private val samples = ArrayDeque<Pair<Long, Long>>() // (bytes, ms)

    /** تسجيل عينة نقل: بايت > 0 وزمن > 0. */
    fun record(bytes: Long, elapsedMs: Long): Boolean {
        if (bytes <= 0 || elapsedMs <= 0) return false
        if (samples.size >= maxSamples) samples.removeFirst()
        samples.addLast(Pair(bytes, elapsedMs))
        return true
    }

    /** سرعة متوسطة بايت/ثانية عبر كل العينات. */
    fun avgBytesPerSec(): Long {
        if (samples.isEmpty()) return 0
        val totalB = samples.sumOf { it.first }
        val totalMs = samples.sumOf { it.second }
        if (totalMs == 0L) return 0
        return totalB * 1000 / totalMs
    }

    /** سرعة آخر عينة فقط. */
    fun instantBytesPerSec(): Long {
        val last = samples.lastOrNull() ?: return 0
        return if (last.second == 0L) 0 else last.first * 1000 / last.second
    }

    /** زمن متبقٍ تقدير بمللي ثانية للبايتات المتبقية. */
    fun etaMs(remainingBytes: Long): Long {
        if (remainingBytes < 0) return -1
        val speed = avgBytesPerSec()
        if (speed == 0L) return -1
        return remainingBytes * 1000 / speed
    }

    fun sampleCount(): Int = samples.size

    fun reset() = samples.clear()
}
