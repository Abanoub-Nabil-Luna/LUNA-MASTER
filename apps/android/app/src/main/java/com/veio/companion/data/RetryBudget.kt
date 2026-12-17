package com.veio.companion.data

/**
 * ميزانية إعادة المحاولة المشتركة (نظام #21).
 *
 * دلو رموز (token bucket) يحدّ كم مرة قد يعيد رفيق Android المحاولة خلال
 * دقيقة واحدة عبر كل نقاط النهاية معًا، حتى لا يقصف خادم LUNA المحلي عند
 * عطل حقيقي. تُستهلك رمزًا لكل محاولة إعادة، ويُعاد ملؤه بمعدل ثابت بالزمن
 * المحقون — بلا مؤقتات خفية وبلا خيوط.
 *
 * القرار محلي صرف: لا شبكة ولا ملفات ولا أذونات. الطبقة العليا تقرر ماذا
 * تعني "رفض الميزانية" (تراجع لاحق، صمت، تسجيل حدث).
 */
class RetryBudget(
    private val capacity: Int,
    private val refillPerMinute: Double,
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    init {
        require(capacity > 0) { "سعة الدلو يجب أن تكون موجبة" }
        require(refillPerMinute > 0.0) { "معدل الإعادة يجب أن يكون موجبًا" }
    }

    private var tokens: Double = capacity.toDouble()
    private var lastRefillMs: Long = 0L
    private var started: Boolean = false

    /**
     * محاولة صرف عدد رموز لمحاولة إعادة واحدة.
     * يُعيد ملء الدلو حسب الزمن المنقضي أولًا (تجميع كسور الدقائق بدقة).
     */
    @Synchronized
    fun trySpend(count: Int = 1): Boolean {
        require(count > 0) { "المبلغ المصروف يجب أن يكون موجبًا" }
        refill()
        if (count > capacity) return false
        if (tokens < count) return false
        tokens -= count
        return true
    }

    /** عدد الرموز المتاحة الآن (تقريب لأسفل بعد الإعادة الملء الحالية). */
    @Synchronized
    fun available(): Int {
        refill()
        return tokens.toInt()
    }

    /** هل الدلو فارغ تمامًا الآن؟ */
    @Synchronized
    fun exhausted(): Boolean {
        refill()
        return tokens < 1.0
    }

    /** إعادة الضبط اليدوي (بعد تغيّر الشبكة مثلًا). */
    @Synchronized
    fun reset() {
        tokens = capacity.toDouble()
        lastRefillMs = 0L
        started = false
    }

    @Synchronized
    fun snapshot(): Snapshot = Snapshot(available = tokens, capacity = capacity, refillPerMinute = refillPerMinute)

    data class Snapshot(val available: Double, val capacity: Int, val refillPerMinute: Double)

    private fun refill() {
        val now = clock()
        if (!started) {
            lastRefillMs = now
            started = true
            return
        }
        val elapsedMs = (now - lastRefillMs).coerceAtLeast(0L)
        if (elapsedMs == 0L) return
        val gained = elapsedMs * refillPerMinute / 60_000.0
        tokens = minOf(capacity.toDouble(), tokens + gained)
        lastRefillMs = now
    }
}
