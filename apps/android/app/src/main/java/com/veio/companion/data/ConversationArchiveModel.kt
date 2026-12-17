package com.veio.companion.data

/**
 * أرشفة محادثات (نموذج): أرشفة/استعادة، منع أرشفة مثبتة،
 * حصر السعة، وقراءة الأرشيف بترتيب زمني.
 */
class ConversationArchiveModel(private val capacity: Int = 200) {
    init { require(capacity in 10..1000) { "السعة 10..1000" } }

    data class Conv(val id: String, val title: String, val lastTs: Long)

    private val archived = ArrayDeque<Conv>()

    /** أرشفة محادثة: مرفوضة إن مثبتة أو موجودة أصلًا. */
    fun archive(conv: Conv, pinned: Boolean): Boolean {
        if (conv.id.isBlank()) return false
        if (pinned) return false
        if (archived.any { it.id == conv.id }) return false
        if (archived.size >= capacity) archived.removeLast()
        archived.addFirst(conv)
        return true
    }

    /** استعادة: إزالة من الأرشيف وإرجاعها. */
    fun restore(id: String): Conv? {
        val idx = archived.indexOfFirst { it.id == id }
        if (idx < 0) return null
        return archived.removeAt(idx)
    }

    fun isArchived(id: String): Boolean = archived.any { it.id == id }

    /** الأرشيف بترتيب الأحدث أرشفةً أولًا. */
    fun list(limit: Int = 50): List<Conv> =
        archived.take(limit.coerceAtLeast(0))

    fun size(): Int = archived.size

    fun clear() = archived.clear()
}
