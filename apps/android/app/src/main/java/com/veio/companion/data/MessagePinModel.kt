package com.veio.companion.data

/**
 * تثبيت رسائل داخل محادثة: حد 3 لكل محادثة، الأحدث تثبيتًا
 * أولًا، مع قصاصة عرض مختصرة. مغلق وقابل للاختبار.
 */
class MessagePinModel(
    private val maxPerConversation: Int = 3,
    private val snippetCap: Int = 60
) {
    data class Pinned(val messageId: String, val snippet: String, val pinnedAt: Long)

    init {
        require(maxPerConversation in 1..10) { "حد التثبيت غير منطقي" }
        require(snippetCap > 0) { "سقف القصاصة موجب" }
    }

    private val byConversation = HashMap<String, ArrayList<Pinned>>()

    /** تثبيت رسالة؛ يعيد الرسالة المُزالة (الأقدم) عند التجاوز أو null. */
    fun pin(conversationId: String, messageId: String, text: String, atMillis: Long): Pinned? {
        require(conversationId.isNotBlank() && messageId.isNotBlank()) { "معرفات مطلوبة" }
        require(atMillis >= 0) { "زمن سالب" }
        val list = byConversation.getOrPut(conversationId) { ArrayList() }
        list.removeAll { it.messageId == messageId }
        val snippet = text.replace("\n", " ").trim().let {
            if (it.length > snippetCap) it.take(snippetCap - 1) + "…" else it
        }
        list.add(0, Pinned(messageId, snippet, atMillis))
        var evicted: Pinned? = null
        while (list.size > maxPerConversation) {
            evicted = list.removeAt(list.size - 1)
        }
        return evicted
    }

    /** إزالة تثبيت رسالة؛ True إن كانت مثبتة. */
    fun unpin(conversationId: String, messageId: String): Boolean {
        val list = byConversation[conversationId] ?: return false
        return list.removeAll { it.messageId == messageId }
    }

    /** المثبتات بالترتيب المعروض (الأحدث أولًا). */
    fun pinned(conversationId: String): List<Pinned> =
        byConversation[conversationId]?.toList() ?: emptyList()

    /** هل الرسالة مثبتة في هذه المحادثة؟ */
    fun isPinned(conversationId: String, messageId: String): Boolean =
        pinned(conversationId).any { it.messageId == messageId }

    /** سطر شريط التثبيت: «📌 3» أو نص فارغ. */
    fun barText(conversationId: String): String {
        val n = pinned(conversationId).size
        return if (n == 0) "" else "\uD83D\uDCCC " + n
    }

    /** تفريغ تثبيت محادثة كاملة (عند أرشفتها مثلًا). */
    fun clear(conversationId: String): Int {
        val list = byConversation.remove(conversationId) ?: return 0
        return list.size
    }
}
