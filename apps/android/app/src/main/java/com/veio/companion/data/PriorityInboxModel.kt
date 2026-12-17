package com.veio.companion.data

/**
 * صندوق الأولوية: ترتيب محادثات العرض بحسب أهمية مغلقة —
 * غير المقروء من جهة اتصال مهمة أولًا، ثم غير المقروء، ثم
 * البقية بأحدث نشاط. لا تعلم آلي بأهمية بشرية.
 */
class PriorityInboxModel(
    private val importantContacts: Set<String> = emptySet()
) {
    data class Thread(
        val id: String,
        val contact: String,
        val unread: Int,
        val lastActivityMs: Long,
        val pinned: Boolean = false
    )

    fun score(t: Thread): Int {
        var s = 0
        if (t.pinned) s += 100
        if (t.unread > 0) s += 50
        if (t.contact in importantContacts) s += 30
        s += (t.lastActivityMs / 1_000_000).toInt().coerceAtMost(9)
        return s
    }

    fun rank(threads: List<Thread>): List<Thread> =
        threads.sortedWith(compareByDescending<Thread> { score(it) }.thenByDescending { it.lastActivityMs })

    fun urgent(threads: List<Thread>): List<Thread> =
        rank(threads).filter { it.unread > 0 && (it.pinned || it.contact in importantContacts) }

    fun quiet(threads: List<Thread>): List<Thread> =
        threads.filter { it.unread == 0 && !it.pinned }
}
