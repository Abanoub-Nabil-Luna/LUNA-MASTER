package com.veio.companion.data

/**
 * خريطة حرارة نشاط أسبوعية: 7 أيام × 24 ساعة، عدّاد لكل خلية،
 * مستوى لون 0-4، وقراءة أوقات الذروة. أرقام مُمررة فقط.
 */
class ActivityHeatmap {
    private val cells = Array(7) { IntArray(24) }

    fun record(day: Int, hour: Int, n: Int = 1): Boolean {
        if (day !in 0..6 || hour !in 0..23 || n < 0) return false
        cells[day][hour] += n
        return true
    }

    fun value(day: Int, hour: Int): Int =
        if (day in 0..6 && hour in 0..23) cells[day][hour] else 0

    /** مستوى لون 0-4 بحسب نسبي لأعلى قيمة. */
    fun level(day: Int, hour: Int): Int {
        val max = cells.maxOf { it.max() }
        if (max == 0) return 0
        val v = value(day, hour)
        return ((v * 4) / max).coerceIn(0, 4)
    }

    /** ذروة الأسبوع: (يوم، ساعة) بأعلى قيمة، أو null لسجل فارغ. */
    fun peak(): Pair<Int, Int>? {
        var best: Pair<Int, Int>? = null
        var bestV = 0
        for (d in 0..6) for (h in 0..23) {
            if (cells[d][h] > bestV) { bestV = cells[d][h]; best = Pair(d, h) }
        }
        return best
    }

    fun weekTotal(): Int = cells.sumOf { it.sum() }

    fun dayTotal(day: Int): Int = if (day in 0..6) cells[day].sum() else 0

    fun reset() { for (d in 0..6) cells[d].fill(0) }
}
