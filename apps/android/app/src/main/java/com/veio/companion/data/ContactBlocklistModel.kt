package com.veio.companion.data

/**
 * قائمة حظر جهات (نموذج): حظر/رفع حظر بسبب اختياري،
 * منع رسائل المحجوب، وسقف قائمة. بلا شبكة.
 */
class ContactBlocklistModel(private val capacity: Int = 100) {
    init { require(capacity in 5..1000) { "السعة 5..1000" } }

    data class Block(val contactId: String, val reason: String, val ts: Long)

    private val blocked = LinkedHashMap<String, Block>()

    fun block(contactId: String, reason: String, ts: Long): Boolean {
        if (contactId.isBlank() || contactId.length > 64) return false
        if (blocked.containsKey(contactId)) return false
        if (blocked.size >= capacity) return false
        blocked[contactId] = Block(contactId, reason.take(100), ts)
        return true
    }

    fun unblock(contactId: String): Boolean = blocked.remove(contactId) != null

    fun isBlocked(contactId: String): Boolean = blocked.containsKey(contactId)

    /** قرار استقبال رسالة: المحجوب مرفوض دائمًا. */
    fun acceptIncoming(contactId: String): Boolean = !isBlocked(contactId)

    fun list(): List<Block> = blocked.values.toList()

    fun size(): Int = blocked.size

    fun clear() = blocked.clear()
}
