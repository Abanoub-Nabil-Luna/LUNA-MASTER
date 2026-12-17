package com.veio.companion.data

/**
 * مؤشر ذروة صوتية للعرض (نموذج): تتبع ذروة متحركة مع
 * انحدار تدريجي وكشف قص متكرر، بعينات 0..100 فقط.
 */
class AudioPeakIndicator(private val clipStreakLimit: Int = 5) {
    init { require(clipStreakLimit in 2..20) { "حد القص 2..20" } }

    private var peak = 0
    private var clipStreak = 0

    /** استيعاب عينة 0..100؛ يحدّث الذروة وسلسلة القص. */
    fun sample(value: Int): Boolean {
        if (value !in 0..100) return false
        if (value > peak) peak = value
        clipStreak = if (value >= 95) clipStreak + 1 else 0
        return true
    }

    fun peakValue(): Int = peak

    /** انحدار الذروة خطوة (للحركة الناعمة). */
    fun decay(by: Int = 3): Int {
        if (by < 0) return peak
        peak = (peak - by).coerceAtLeast(0)
        return peak
    }

    fun isClipping(): Boolean = clipStreak >= clipStreakLimit

    fun clipStreakValue(): Int = clipStreak

    fun reset() { peak = 0; clipStreak = 0 }
}
