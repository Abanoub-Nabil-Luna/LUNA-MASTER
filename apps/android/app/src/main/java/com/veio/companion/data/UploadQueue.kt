package com.veio.companion.data

/** حالة عنصر في طابور رفع المرفقات (نظام #21) — آلة حالات نقية بلا خيوط ولا شبكة. */
enum class UploadState { QUEUED, IN_FLIGHT, RETRY_WAITING, DONE, FAILED }

/** مهمة رفع مرفق: وصف فقط — المحتوى نفسه لا يمر هنا ولا يُحفظ في الطابور. */
data class UploadTask(
    val id: String,
    val kind: String,
    val fileName: String,
    val sizeBytes: Long
)

/**
 * سياسة إعادة المحاولة بتراجع أُسّي بسقف ثابت وjitter محقون (قابل للتحديد في
 * الاختبارات): المحاولة رقم n تنتظر baseDelay × 2^(n-1) بحد maxDelay، وتُخصم
 * نسبة jitter عشوائية منها. سقف المحاولات شامل للمحاولة الأولى.
 */
class RetryPolicy(
    private val maxAttempts: Int = 5,
    private val baseDelayMs: Long = 2_000L,
    private val maxDelayMs: Long = 60_000L,
    private val jitterRatio: Double = 0.25,
    private val random01: () -> Double = { Math.random() }
) {
    init {
        require(maxAttempts >= 1) { "سقف المحاولات يجب أن يكون 1 على الأقل." }
        require(baseDelayMs > 0L) { "أساس التأخير يجب أن يكون موجبًا." }
        require(maxDelayMs >= baseDelayMs) { "سقف التأخير لا يقل عن الأساس." }
        require(jitterRatio in 0.0..1.0) { "نسبة jitter بين 0 و1." }
    }

    val attemptsLimit: Int
        get() = maxAttempts

    /** هل تُجدول إعادة بعد فشل المحاولة رقم attempt (تبدأ من 1)؟ */
    fun shouldRetry(attempt: Int): Boolean = attempt in 1 until maxAttempts

    /** تأخير الانتظار قبل إعادة المحاولة رقم attempt (مللي ثانية، بلا سالب). */
    fun delayFor(attempt: Int): Long {
        val capped = attempt.coerceIn(1, 31)
        val exponential = baseDelayMs * (1L shl (capped - 1))
        val bounded = minOf(exponential, maxDelayMs)
        val jitter = (bounded.toDouble() * jitterRatio * random01()).toLong()
        return (bounded - jitter).coerceAtLeast(0L)
    }
}

/**
 * طابور رفع نقّي يدير حالات العناصر وقرارات الإعادة فقط: المستهلك على الجهاز
 * (ViewModel) يسحب العنصر الجاهز ويعلن نتيجة كل محاولة، والقرار يعاد هنا.
 * الترتيب إدراج FIFO، والعناصر المنتظرة على تراجع لا تُسحب قبل موعدها.
 * لا خيوط ولا شبكة ولا محتوى ملفات هنا؛ الديمومة عبر إعادة تشغيل العملية
 * رهينة تنفيذ الجهاز لاحقًا (كما هو موثق في قائمة القبول).
 */
class UploadQueue(private val retryPolicy: RetryPolicy = RetryPolicy()) {
    private class Record(val task: UploadTask) {
        var state: UploadState = UploadState.QUEUED
        var attempts: Int = 0
        var readyAtMs: Long = 0L
    }

    private val lock = Any()
    private val records = LinkedHashMap<String, Record>()

    /** إضافة مهمة؛ false إذا كان المعرف مكررًا أو فارغًا. */
    fun add(task: UploadTask): Boolean {
        if (task.id.isBlank()) return false
        synchronized(lock) {
            if (records.containsKey(task.id)) return false
            records[task.id] = Record(task)
            return true
        }
    }

    /**
     * سحب أول مهمة جاهزة (QUEUED، أو RETRY_WAITING انتهى انتظارها) وتحويلها
     * IN_FLIGHT مع عدّ المحاولة. null إن لم يوجد جاهز الآن.
     */
    fun nextReady(nowMs: Long): UploadTask? {
        synchronized(lock) {
            for (record in records.values) {
                val ready = when (record.state) {
                    UploadState.QUEUED -> true
                    UploadState.RETRY_WAITING -> nowMs >= record.readyAtMs
                    else -> false
                }
                if (ready) {
                    record.state = UploadState.IN_FLIGHT
                    record.attempts += 1
                    return record.task
                }
            }
            return null
        }
    }

    /** نجاح المحاولة الجارية: DONE نهائي. false لو المهمة غير جارية أو مجهولة. */
    fun recordSuccess(id: String): Boolean {
        synchronized(lock) {
            val record = records[id] ?: return false
            if (record.state != UploadState.IN_FLIGHT) return false
            record.state = UploadState.DONE
            return true
        }
    }

    /**
     * فشل المحاولة الجارية: تُجدول إعادة بتراجع أو تُعلن FAILED نهائيًا.
     * يعيد true لو جُدولت إعادة.
     */
    fun recordFailure(id: String, nowMs: Long): Boolean {
        synchronized(lock) {
            val record = records[id] ?: return false
            if (record.state != UploadState.IN_FLIGHT) return false
            if (retryPolicy.shouldRetry(record.attempts)) {
                record.state = UploadState.RETRY_WAITING
                record.readyAtMs = nowMs + retryPolicy.delayFor(record.attempts)
                return true
            }
            record.state = UploadState.FAILED
            return false
        }
    }

    fun stateOf(id: String): UploadState? = synchronized(lock) { records[id]?.state }

    fun attemptsOf(id: String): Int = synchronized(lock) { records[id]?.attempts ?: 0 }

    fun readyAtMsOf(id: String): Long = synchronized(lock) { records[id]?.readyAtMs ?: 0L }

    /** لقطة للعرض: مهمة + حالة بترتيب الإدراج (نسخة آمنة). */
    fun snapshot(): List<Pair<UploadTask, UploadState>> = synchronized(lock) {
        records.values.map { it.task to it.state }
    }

    fun countIn(state: UploadState): Int = synchronized(lock) { records.values.count { it.state == state } }

    fun size(): Int = synchronized(lock) { records.size }

    /** إزالة المنجز فقط — نظافة دورية آمنة تعيد عدد المحذوف. */
    fun clearDone(): Int = synchronized(lock) {
        val done = records.filterValues { it.state == UploadState.DONE }.keys
        done.forEach { records.remove(it) }
        done.size
    }

    fun remove(id: String): Boolean = synchronized(lock) { records.remove(id) != null }
}
