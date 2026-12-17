package com.veio.companion.data

/**
 * إيصالات القراءة الصادرة: يقرر متى يُبلغ الخادم "قرأت رسائلك"
 * (فقط بعد فتح فعلي، وبعد دقيقة تأخير لتجميع الدفعات، وبلا إيصال
 * لأي رسالة حساسة معلّمة).
 */
class ReadReceiptModel(
    private val batchDelayMs: Long = 60_000
) {
    data class Pending(val id: String, val readAtMs: Long, val sensitive: Boolean)

    private val pending = LinkedHashMap<String, Pending>()
    private var oldestAtMs = 0L

    fun onOpened(id: String, atMs: Long, sensitive: Boolean) {
        if (id.isBlank() || sensitive) return // الحساسة بلا إيصال
        if (!pending.containsKey(id)) pending[id] = Pending(id, atMs, sensitive)
        if (oldestAtMs == 0L || atMs < oldestAtMs) oldestAtMs = atMs
    }

    /** جاهزية الدفعة: مضى تأخير التجميع ولدينا بنود. */
    fun readyToFlush(nowMs: Long): Boolean =
        pending.isNotEmpty() && oldestAtMs > 0 && nowMs - oldestAtMs >= batchDelayMs

    fun flush(): List<String> {
        val ids = pending.keys.toList()
        pending.clear()
        oldestAtMs = 0
        return ids
    }

    fun pendingCount(): Int = pending.size

    /** قرار شاشة العين: هل نظهر "مقروء" للمستخدم عن رسالة معينة؟ */
    fun showReadTick(trackerStatus: MessageDeliveryTracker.Status?): Boolean =
        trackerStatus == MessageDeliveryTracker.Status.READ
}
