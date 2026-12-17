package com.veio.companion.data

/**
 * تاريخ البطارية المحلي: يخزن عينات (زمن، نسبة، شاحن) بحد مغلق
 * ويقدّر معدل النفاد بالساعة من آخر نافذة — يساعد سياسة المزامنة
 * على قرارات أذكى ("البطارية تنفد سريعًا اليوم، خفّف").
 */
class BatteryHistoryModel(
    private val maxSamples: Int = 96 // 96 عينة = كل ربع ساعة ليوم
) {
    data class Sample(val atMs: Long, val percent: Int, val charging: Boolean)

    private val samples = ArrayDeque<Sample>()

    fun add(atMs: Long, percent: Int, charging: Boolean): Boolean {
        if (percent !in 0..100) return false
        samples.addLast(Sample(atMs, percent, charging))
        while (samples.size > maxSamples) samples.removeFirst()
        return true
    }

    fun size(): Int = samples.size

    /** معدل النفاد: نسبة مئوية/ساعة (سالب = ينفد) من آخر نافذة ساعتين بلا شاحن. */
    fun drainPerHour(windowMs: Long = 2 * 3_600_000): Double? {
        val eligible = samples.filter { !it.charging }
        if (eligible.size < 2) return null
        val first = eligible.first()
        val last = eligible.last()
        if (last.atMs - first.atMs < windowMs / 2) return null
        val dPercent = last.percent - first.percent
        val hours = (last.atMs - first.atMs) / 3_600_000.0
        return dPercent / hours
    }

    /** قراءة توصية: خفف أم عادي — للمزامنة. */
    fun recommendation(): String {
        val d = drainPerHour() ?: return "بيانات غير كافية بعد — عادي"
        return when {
            d <= -15 -> "نفاد سريع — خفف المزامنة والمرفقات"
            d <= -5 -> "نفاد معتاد — وضع عادي"
            else -> "بطارية مستقرة أو تشحن — وضع كامل"
        }
    }

    fun all(): List<Sample> = samples.toList()

    fun clear() = samples.clear()
}
