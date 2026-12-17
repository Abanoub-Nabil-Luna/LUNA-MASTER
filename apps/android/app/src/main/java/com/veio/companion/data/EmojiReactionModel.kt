package com.veio.companion.data

/**
 * تفاعلات إيموجي على رسالة: مجموعة محصورة من الرموز، تفاعل
 * واحد لكل مستخدم لكل رسالة (تبديل)، وعدّادات مرتبة.
 */
class EmojiReactionModel(private val allowed: List<String> = listOf("👍", "❤️", "😂", "😮", "😢")) {
    private val byMessage = HashMap<String, MutableMap<String, String>>() // msgId -> user -> emoji

    fun toggle(msgId: String, user: String, emoji: String): Boolean {
        if (msgId.isBlank() || user.isBlank()) return false
        if (emoji !in allowed) return false
        val map = byMessage.getOrPut(msgId) { HashMap() }
        val cur = map[user]
        return if (cur == emoji) { map.remove(user); true }
        else { map[user] = emoji; true }
    }

    fun counts(msgId: String): List<Pair<String, Int>> =
        (byMessage[msgId] ?: emptyMap()).values.groupingBy { it }.eachCount()
            .entries.sortedWith(compareByDescending<Map.Entry<String, Int>> { it.value }.thenBy { it.key })
            .map { Pair(it.key, it.value) }

    fun userReaction(msgId: String, user: String): String? = byMessage[msgId]?.get(user)

    fun totalFor(msgId: String): Int = byMessage[msgId]?.size ?: 0

    fun allowedList(): List<String> = allowed

    fun clear(msgId: String) { byMessage.remove(msgId) }
}
