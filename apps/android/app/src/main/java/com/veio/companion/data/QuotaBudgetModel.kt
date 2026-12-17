package com.veio.companion.data

/**
 * ميزانية حصة محلية (نموذج): سقف بايت يومي، استهلاك
 * محاسَب، تنبيه عند عتبة، وتصفير يومي يدوي.
 */
class QuotaBudgetModel(private val dailyLimitBytes: Long) {
    init { require(dailyLimitBytes > 0) { "الحد يجب أن يكون موجبًا" } }

    private var usedBytes = 0L
    private var warnThresholdPct = 80

    val used: Long get() = usedBytes
    val remaining: Long get() = (dailyLimitBytes - usedBytes).coerceAtLeast(0)

    fun setWarnThreshold(pct: Int): Boolean {
        if (pct !in 10..100) return false
        warnThresholdPct = pct
        return true
    }

    /** محاولة استهلاك: تقبل كليًا، جزئيًا حتى الحد، أو ترفض. */
    fun consume(bytes: Long): Long {
        if (bytes <= 0) return 0
        val granted = minOf(bytes, remaining)
        usedBytes += granted
        return granted
    }

    fun isExhausted(): Boolean = remaining == 0L

    /** تنبيه: وصل الاستهلاك عتبة التحذير. */
    fun shouldWarn(): Boolean = usedBytes * 100 >= dailyLimitBytes * warnThresholdPct

    /** نسبة الاستهلاك 0..100. */
    fun percentUsed(): Int = ((usedBytes * 100) / dailyLimitBytes).toInt().coerceIn(0, 100)

    fun resetDaily() { usedBytes = 0 }
}
