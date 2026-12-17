package com.veio.companion.data

/**
 * أعمدة الموجة الصوتية للفقاعة: تقليل عينات الطاقة إلى N عمودًا
 * (متوسط التجمعات)، تطبيع 0..1، وتلوين المقطع المشغّل. مغلق.
 */
class WaveformBarsModel(
    private val barCount: Int = 28
) {
    init {
        require(barCount in 4..100) { "عدد أعمدة معقول" }
    }

    /** تقليل العينات إلى أعمدة بنسب 0..1 (متوسط كل تجمع). */
    fun toBars(energy: List<Double>): List<Double> {
        if (energy.isEmpty()) return List(barCount) { 0.0 }
        val peak = energy.maxOrNull() ?: return List(barCount) { 0.0 }
        if (peak <= 0.0) return List(barCount) { 0.0 }
        val out = ArrayList<Double>(barCount)
        val chunk = energy.size.toDouble() / barCount
        for (b in 0 until barCount) {
            val from = Math.floor(b * chunk).toInt()
            val to = Math.min(energy.size, Math.max(from + 1, Math.floor((b + 1) * chunk).toInt()))
            var sum = 0.0
            for (i in from until to) sum += energy[i]
            val avg = sum / (to - from)
            out.add((avg / peak).coerceIn(0.0, 1.0))
        }
        return out
    }

    /** نسبة الأعمدة الملونة حسب موضع التشغيل (0..1). */
    fun filledRatio(positionRatio: Double): Double {
        require(positionRatio in 0.0..1.0) { "موضع بين 0 و1" }
        return positionRatio
    }

    /** عدد الأعمدة الملونة فعليًا. */
    fun filledBars(positionRatio: Double): Int {
        require(positionRatio in 0.0..1.0) { "موضع بين 0 و1" }
        return Math.round(barCount * positionRatio).toInt()
    }

    /** نص مدة مختصر m:ss. */
    fun durationText(totalMillis: Long): String {
        require(totalMillis >= 0) { "مدة غير سالبة" }
        val s = totalMillis / 1000
        return (s / 60).toString() + ":" + String.format("%02d", (s % 60).toInt())
    }
}
