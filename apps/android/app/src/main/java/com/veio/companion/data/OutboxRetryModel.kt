package com.veio.companion.data

/**
 * إعادة محاولة صادر الرسائل: طابور صغير بحمولة خفيفة، محاولات
 * بحد أقصى، وخطة تراجع ثابتة النمو. لا شبكة هنا — القرار فقط.
 */
class OutboxRetryModel(
    private val maxAttempts: Int = 5,
    private val baseDelayMs: Long = 5_000,
    private val maxItems: Int = 100
) {
    data class Item(val id: String, val payload: String, var attempts: Int = 0, var nextAtMs: Long = 0)

    private val queue = ArrayDeque<Item>()

    fun enqueue(id: String, payload: String, nowMs: Long): Boolean {
        if (id.isBlank() || payload.isBlank()) return false
        if (payload.length > 64 * 1024) return false
        if (queue.size >= maxItems) return false
        queue.addLast(Item(id, payload, 0, nowMs))
        return true
    }

    fun due(nowMs: Long): List<Item> = queue.filter { it.nextAtMs <= nowMs }

    fun markFailed(id: String, nowMs: Long): Boolean {
        val item = queue.firstOrNull { it.id == id } ?: return false
        item.attempts++
        if (item.attempts >= maxAttempts) {
            queue.remove(item)
            return false // حُذف بعد استنفاد المحاولات
        }
        item.nextAtMs = nowMs + baseDelayMs * item.attempts
        return true
    }

    fun markSent(id: String): Boolean = queue.removeAll { it.id == id }

    fun size(): Int = queue.size

    fun attemptsOf(id: String): Int = queue.firstOrNull { it.id == id }?.attempts ?: 0
}
