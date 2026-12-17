package com.veio.companion.data

/**
 * صف انتظار إرسال الرسائل: ترتيب حفظ، أولوية رسائل نظام،
 * محاولات بحد، وإرسال دفعات عند توفر الاتصال فقط.
 */
class SendQueueModel(
    private val maxItems: Int = 100,
    private val maxAttempts: Int = 5
) {
    data class Outgoing(val id: String, val text: String, val urgent: Boolean, var attempts: Int = 0)

    private val items = ArrayDeque<Outgoing>()

    fun enqueue(id: String, text: String, urgent: Boolean = false): Boolean {
        if (id.isBlank() || text.isBlank()) return false
        if (items.any { it.id == id }) return false
        if (items.size >= maxItems) return false
        if (urgent) items.addFirst(Outgoing(id, text, urgent))
        else items.addLast(Outgoing(id, text, urgent))
        return true
    }

    /** المستحق الآن: العاجل أولًا ثم الأقدم. */
    fun ready(connected: Boolean): List<Outgoing> {
        if (!connected) return emptyList()
        return items.sortedWith(compareByDescending<Outgoing> { it.urgent }.thenBy { items.indexOf(it) })
    }

    fun markFailed(id: String): Boolean {
        val idx = items.indexOfFirst { it.id == id }
        if (idx < 0) return false
        val it = items[idx]
        it.attempts++
        if (it.attempts >= maxAttempts) {
            items.removeAt(idx)
            return false // أُسقط نهائيًا
        }
        return true
    }

    fun markSent(id: String): Boolean = items.removeAll { it.id == id }

    fun attemptsOf(id: String): Int = items.firstOrNull { it.id == id }?.attempts ?: 0

    fun size(): Int = items.size

    fun urgentCount(): Int = items.count { it.urgent }
}
