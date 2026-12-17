package com.veio.companion.data

/**
 * طابور واردات المشاركة: ما استُلم من المشاركة يُصفّ بالترتيب،
 * بسقف عددي، وتكرار يُرفض مؤقتًا، ومسح عند المعالجة.
 */
class IncomingShareQueue(private val maxItems: Int = 20) {
    data class Item(val id: String, val kind: String, val ref: String, val atMs: Long)

    private val queue = ArrayDeque<Item>()

    fun enqueue(id: String, kind: String, ref: String, atMs: Long): Boolean {
        if (id.isBlank() || kind.isBlank() || ref.isBlank()) return false
        if (queue.any { it.id == id }) return false
        if (queue.size >= maxItems) return false
        queue.addLast(Item(id, kind, ref, atMs))
        return true
    }

    fun peek(): Item? = queue.firstOrNull()

    fun pop(): Item? = queue.removeFirstOrNull()

    fun remove(id: String): Boolean = queue.removeAll { it.id == id }

    fun size(): Int = queue.size

    fun clear() = queue.clear()

    fun kinds(): List<String> = queue.map { it.kind }
}
