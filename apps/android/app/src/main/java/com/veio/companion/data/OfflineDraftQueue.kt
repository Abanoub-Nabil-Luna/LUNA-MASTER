package com.veio.companion.data

/**
 * طابور مسودات دون اتصال (نموذج): مسودات بانتظار اتصال
 * الخادم المحلي، حد أقصى، أقدم أولًا عند الصرف، وإعادة
 * جدولة الفاشل في النهاية. بلا شبكة.
 */
class OfflineDraftQueue(private val capacity: Int = 100) {
    init { require(capacity in 5..1000) { "السعة 5..1000" } }

    data class Draft(val id: String, val convId: String, val text: String, val ts: Long) {
        var attempts: Int = 0
    }

    private val queue = ArrayDeque<Draft>()

    /** إضافة مسودة؛ نص فارغ أو معرف مكرر مرفوض. */
    fun enqueue(id: String, convId: String, text: String, ts: Long): Boolean {
        if (id.isBlank() || text.isBlank()) return false
        if (queue.any { it.id == id }) return false
        if (queue.size >= capacity) queue.removeFirst() // إسقاط الأقدم
        queue.addLast(Draft(id, convId, text.take(2000), ts))
        return true
    }

    /** صرف أقدم مسودة للإرسال (يبقى فيها حتى التأكيد). */
    fun peek(): Draft? = queue.firstOrNull()

    /** تأكيد إرسال: إزالة من الطابور. */
    fun confirmSent(id: String): Boolean =
        queue.removeAll { it.id == id }

    /** فشل إرسال: عدّاد محاولات + نقل لنهاية الطابور. */
    fun requeueFailed(id: String, maxAttempts: Int = 5): Boolean {
        val d = queue.firstOrNull { it.id == id } ?: return false
        d.attempts += 1
        if (d.attempts >= maxAttempts) {
            queue.remove(d)
            return false // حُجبت نهائيًا
        }
        queue.remove(d)
        queue.addLast(d)
        return true
    }

    fun size(): Int = queue.size

    fun pendingFor(convId: String): List<Draft> =
        queue.filter { it.convId == convId }

    fun clear() = queue.clear()
}
