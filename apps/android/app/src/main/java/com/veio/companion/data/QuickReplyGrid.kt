package com.veio.companion.data

/**
 * شبكة ردود سريعة: قائمة محصورة من الردود الجاهزة، استخدام
 * يرفع ترتيب الرد، وحد أقصى للقائمة المعروضة.
 */
class QuickReplyGrid(
    private val maxVisible: Int = 6
) {
    data class Reply(val id: String, var usedCount: Int = 0)

    private val replies = LinkedHashMap<String, Reply>()

    fun add(id: String, initialUse: Int = 0): Boolean {
        if (id.isBlank() || initialUse < 0) return false
        val existing = replies[id]
        if (existing != null) {
            existing.usedCount += initialUse
            return true
        }
        replies[id] = Reply(id, initialUse)
        return true
    }

    fun use(id: String): Boolean {
        val r = replies[id] ?: return false
        r.usedCount++
        return true
    }

    fun visible(): List<String> =
        replies.values.sortedByDescending { it.usedCount }.take(maxVisible).map { it.id }

    fun useCount(id: String): Int = replies[id]?.usedCount ?: 0

    fun size(): Int = replies.size
}
