package com.veio.companion.data

/**
 * نموذج نطاق تواريخ للعرض: يوم/أسبوع/شهر سريع، وحد أقصى
 * للامتداد (سنة)، وحساب حدود مطلقة من نقطة مرجعية.
 */
class DateRangeFilterModel(private val maxSpanDays: Int = 365) {
    enum class Preset(val days: Int, val label: String) {
        TODAY(1, "اليوم"),
        WEEK(7, "الأسبوع"),
        MONTH(30, "الشهر"),
        CUSTOM(0, "مخصص")
    }

    var preset: Preset = Preset.WEEK
        private set
    private var customFromMs = 0L
    private var customToMs = 0L
    private val dayMs = 24L * 60 * 60 * 1000

    fun setPreset(p: Preset) { preset = p }

    fun setCustom(fromMs: Long, toMs: Long): Boolean {
        if (fromMs < 0 || toMs < fromMs) return false
        if ((toMs - fromMs) / dayMs > maxSpanDays) return false
        customFromMs = fromMs
        customToMs = toMs
        preset = Preset.CUSTOM
        return true
    }

    /** حدود مطلقة: [من، إلى) بالنسبة للمرجع الآن. */
    fun resolve(nowMs: Long): Pair<Long, Long> = when (preset) {
        Preset.TODAY -> Pair(nowMs - dayMs, nowMs)
        Preset.WEEK -> Pair(nowMs - 7 * dayMs, nowMs)
        Preset.MONTH -> Pair(nowMs - 30 * dayMs, nowMs)
        Preset.CUSTOM -> Pair(customFromMs, customToMs)
    }

    fun label(): String = preset.label

    fun spanDays(): Int {
        val (a, b) = resolve(0)
        return ((b - a) / dayMs).toInt()
    }

    fun isValid(): Boolean {
        val (a, b) = resolve(0)
        return b >= a
    }
}
