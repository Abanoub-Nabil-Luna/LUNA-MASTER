package com.veio.companion.data

/**
 * مقياس مستوى صوت للعرض: عينات 0..100 إلى شرائط محصورة
 * (10 شرائط)، ذروة متحركة، وتحذير قص (فوق 95 باستمرار).
 */
class AudioLevelMeter(private val bars: Int = 10) {
    init {
        require(bars in 4..20) { "عدد شرائط خارج النطاق" }
    }

    private var peak = 0
    private var clipStreak = 0

    /** شريط العرض لعينة (0..100): 0..bars. */
    fun barFor(sample: Int): Int {
        require(sample in 0..100) { "عينة خارج النطاق" }
        if (sample > peak) peak = sample
        clipStreak = if (sample >= 95) clipStreak + 1 else 0
        return (sample * bars) / 100
    }

    fun currentPeak(): Int = peak

    /** إسقاط الذروة تدريجيًا (استدعاء دوري). */
    fun decay(by: Int = 5): Int {
        peak = (peak - by).coerceAtLeast(0)
        return peak
    }

    fun isClipping(): Boolean = clipStreak >= 5

    fun reset() {
        peak = 0
        clipStreak = 0
    }
}
