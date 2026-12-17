package com.veio.companion.data

/**
 * عدّاد الشارة: غير المقروء لكل محادثة + الإجمالي مع سقف عرض
 * (99+). كل القرارات مغلقة والوقت يُمرر من الخارج.
 */
class BadgeCounterModel(
    private val displayCap: Int = 99,
    private val perConversationCap: Int = 999
) {
    init {
        require(displayCap >= 0 && perConversationCap >= displayCap) { "سقوف غير منطقية" }
    }

    private val unread = LinkedHashMap<String, Int>()

    /** وصول رسالة جديدة إلى محادثة (غير مقروءة افتراضيًا). */
    fun onMessageArrived(conversationId: String): Int {
        require(conversationId.isNotBlank()) { "معرف فارغ" }
        val next = (unread[conversationId] ?: 0) + 1
        unread[conversationId] = minOf(next, perConversationCap)
        return unread[conversationId]!!
    }

    /** قراءة المحادثة: تصفير عدّادها. */
    fun onConversationRead(conversationId: String): Int {
        unread.remove(conversationId)
        return 0
    }

    /** الإجمالي الخام لغير المقروء. */
    fun totalUnread(): Int = unread.values.sum()

    /** ما يُعرض على الشارة مع السقف (99+). */
    fun displayTotal(): String {
        val t = totalUnread()
        return if (t > displayCap) displayCap.toString() + "+" else t.toString()
    }

    /** ما يُعرض على محادثة معيّنة. */
    fun displayFor(conversationId: String): String {
        val t = unread[conversationId] ?: 0
        return if (t > displayCap) displayCap.toString() + "+" else t.toString()
    }

    /** إخفاء الشارة كليًا (تفضيل خصوصية). */
    fun hideBadge(): Boolean = false

    /** لقطة عدد المحادثات غير المقروءة. */
    fun conversationsWithUnread(): Int = unread.size
}
