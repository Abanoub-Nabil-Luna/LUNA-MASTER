package com.veio.companion.data

/**
 * لوحة تفاعلات (نموذج): شمائل تفاعل محصورة، عدّاد لكل
 * تفاعل لكل رسالة، تفاعل واحد لكل مستخدم (تبديل)، وحصر.
 */
class ReactionPaletteModel {
    val palette = listOf("👍", "❤️", "😂", "😮", "😢", "🙏")

    data class State(val reactions: MutableMap<String, MutableSet<String>>)

    private val byMessage = mutableMapOf<String, State>()

    /** تفاعل مستخدم: تفاعل واحد لكل مستخدم — تبديل تلقائي. */
    fun react(messageId: String, emoji: String, userId: String): Boolean {
        if (messageId.isBlank() || userId.isBlank()) return false
        if (emoji !in palette) return false
        val st = byMessage.getOrPut(messageId) { State(mutableMapOf()) }
        for ((_, users) in st.reactions) users.remove(userId)
        val users = st.reactions.getOrPut(emoji) { mutableSetOf() }
        users.add(userId)
        return true
    }

    /** إزالة تفاعل مستخدم نهائيًا. */
    fun clear(messageId: String, userId: String): Boolean {
        val st = byMessage[messageId] ?: return false
        var removed = false
        for ((_, users) in st.reactions) removed = users.remove(userId) || removed
        return removed
    }

    fun counts(messageId: String): Map<String, Int> =
        byMessage[messageId]?.reactions?.mapValues { it.value.size }
            ?.filter { it.value > 0 } ?: emptyMap()

    fun myReaction(messageId: String, userId: String): String? =
        byMessage[messageId]?.reactions?.entries
            ?.firstOrNull { entry -> entry.value.contains(userId) }?.key

    fun total(messageId: String): Int =
        counts(messageId).values.sum()
}
