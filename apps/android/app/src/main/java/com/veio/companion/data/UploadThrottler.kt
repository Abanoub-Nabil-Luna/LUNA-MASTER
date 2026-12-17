package com.veio.companion.data

/**
 * منظّم معدل الرفع: يوزع طلبات الرفع على الزمن — بحد طلبات متزامنة
 * ونافذة تهدئة بين الطلبات. JVM خالص، الزمن محقون. يعمل مع
 * RetryBudget (لا يستبدله): هذا يحدد "متى"، والميزانية تحدد "كم مرة".
 */
class UploadThrottler(
    private val minGapMs: Long = 2_000,
    private val maxInFlight: Int = 2
) {
    init {
        require(minGapMs >= 0) { "فجوة غير سالبة" }
        require(maxInFlight in 1..8) { "المتزامن 1..8" }
    }

    private var inFlight = 0
    private var lastStartMs = Long.MIN_VALUE

    data class Slot(val granted: Boolean, val waitMs: Long, val reason: String)

    /** طلب خانة رفع: منح فوري أو انتظار محسوب. */
    fun requestSlot(nowMs: Long): Slot = when {
        inFlight >= maxInFlight ->
            Slot(false, 0, "الحد المتزامن مكتمل (" + maxInFlight + ")")
        lastStartMs != Long.MIN_VALUE && nowMs - lastStartMs < minGapMs ->
            Slot(false, minGapMs - (nowMs - lastStartMs), "فجوة التهدئة بين الطلبات")
        else -> {
            inFlight++
            lastStartMs = nowMs
            Slot(true, 0, "ممنوح")
        }
    }

    fun releaseSlot() {
        if (inFlight > 0) inFlight--
    }

    fun currentInFlight(): Int = inFlight

    /** إجبار إفراغ كل الخانات (عند إعادة تهيئة الشبكة مثلًا). */
    fun reset() {
        inFlight = 0
        lastStartMs = Long.MIN_VALUE
    }
}
