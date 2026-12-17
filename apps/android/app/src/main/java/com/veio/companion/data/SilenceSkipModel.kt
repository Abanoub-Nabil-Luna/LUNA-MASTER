package com.veio.companion.data

/**
 * تخطي الصمت في الصوت: من عينات طاقة دورية وعتبة نسبية يحسب
 * مقاطع الصمت الطويلة المراد إسقاطها من الزمن المعروض. مغلق
 * وبلا وصول لوسائط فعلية.
 */
class SilenceSkipModel(
    private val minSilenceMillis: Long = 700,
    private val noiseFloorRatio: Double = 0.08
) {
    init {
        require(minSilenceMillis > 0) { "حد الصمت موجب" }
        require(noiseFloorRatio in 0.01..0.9) { "عتبة خارج النطاق" }
    }

    data class Segment(val startMillis: Long, val endMillis: Long) {
        fun length(): Long = endMillis - startMillis
    }

    /**
     * مقاطع الصمت: عينات الطاقة موزعة بالتساوي على التسجيل
     * (كل عينة = sampleIntervalMillis)، العتبة نسبة من أقصى طاقة.
     */
    fun detectSilences(energy: List<Double>, sampleIntervalMillis: Long): List<Segment> {
        require(sampleIntervalMillis > 0) { "فاصل العينات موجب" }
        if (energy.isEmpty()) return emptyList()
        val peak = energy.maxOrNull() ?: return emptyList()
        if (peak <= 0.0) return emptyList()
        val threshold = peak * noiseFloorRatio

        val out = ArrayList<Segment>()
        var runStart = -1L
        for (i in energy.indices) {
            val quiet = energy[i] < threshold
            val t = i.toLong() * sampleIntervalMillis
            if (quiet && runStart < 0) runStart = t
            if (!quiet && runStart >= 0) {
                val end = t
                if (end - runStart >= minSilenceMillis) {
                    out.add(Segment(runStart, end))
                }
                runStart = -1
            }
        }
        if (runStart >= 0) {
            val end = energy.size.toLong() * sampleIntervalMillis
            if (end - runStart >= minSilenceMillis) out.add(Segment(runStart, end))
        }
        return out
    }

    /** الزمن الفعلي بعد إسقاط المقاطع. */
    fun compactedDuration(totalMillis: Long, silences: List<Segment>): Long {
        require(totalMillis >= 0) { "مدة غير سالبة" }
        val dropped = silences.sumOf { it.length() }
        return totalMillis - dropped
    }

    /** تحويل زمن مضغوط (بعد التخطي) إلى زمن أصلي. */
    fun originalPosition(compactMillis: Long, silences: List<Segment>): Long {
        require(compactMillis >= 0) { "موضع غير سالب" }
        var pos = compactMillis
        for (s in silences) {
            if (pos >= s.startMillis) pos += s.length() else break
        }
        return pos
    }

    /** وصف مختصر: عدد المقاطع والزمن الموفّر. */
    fun describe(totalMillis: Long, silences: List<Segment>): String {
        val saved = totalMillis - compactedDuration(totalMillis, silences)
        return "مقاطع صمت: " + silences.size + " — توفير " + (saved / 1000) + " ثانية"
    }
}
