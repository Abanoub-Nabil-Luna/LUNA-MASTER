package com.veio.companion.data

/**
 * تجميع رسائل متتالية في فقاعة واحدة: رسائل نفس المرسل ضمن
 * نافذة زمنية قصيرة تُجمَّع، مع إظهار الطابع على الأخيرة فقط.
 */
class ChatBubbleGrouper(private val windowMs: Long = 3 * 60_000) {
    data class Msg(val id: String, val sender: String, val atMs: Long, val mine: Boolean)

    data class Group(val sender: String, val mine: Boolean, val ids: List<String>, val lastAtMs: Long)

    fun group(messages: List<Msg>): List<Group> {
        if (messages.isEmpty()) return emptyList()
        val out = mutableListOf<Group>()
        var cur: Group? = null
        for (m in messages) {
            val g = cur
            val merge = g != null && g.sender == m.sender && g.mine == m.mine && (m.atMs - g.lastAtMs) <= windowMs
            cur = if (merge && g != null) {
                out[out.size - 1] = Group(g.sender, g.mine, g.ids + m.id, m.atMs)
                out[out.size - 1]
            } else {
                Group(m.sender, m.mine, listOf(m.id), m.atMs).also { out.add(it) }
            }
        }
        return out
    }

    /** هل نعرض الطابع لهذه الرسالة (الأخيرة في مجموعتها)؟ */
    fun showTimestamp(group: Group, msgId: String): Boolean = group.ids.lastOrNull() == msgId
}
