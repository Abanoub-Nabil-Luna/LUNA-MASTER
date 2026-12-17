package com.veio.companion.data

/**
 * شريط الإيموجي الحديثة: أحدث المستخدمة بسقف، وتصفية القائمة
 * الكاملة بحذف الحديثة منها (لعرضها مرة واحدة). مغلق.
 */
class EmojiRecentsModel(
    private val recentsCap: Int = 8
) {
    init {
        require(recentsCap in 1..30) { "سقف معقول" }
    }

    private val recents = LinkedHashMap<String, Int>() // إيموجي → عدّاد

    /** اختيار إيموجي: تتصدر الأحدث. */
    fun onPicked(emoji: String): List<String> {
        require(emoji.isNotBlank() && emoji.length <= 8) { "إيموجي غير صالح" }
        val count = (recents[emoji] ?: 0) + 1
        recents.remove(emoji)
        recents[emoji] = count
        while (recents.size > recentsCap) {
            val eldest = recents.entries.iterator()
            eldest.next(); eldest.remove()
        }
        return recents.keys.toList()
    }

    fun recents(): List<String> = recents.keys.toList()

    /** مجموعة كاملة للعرض مع إزالة الحديثة (بلا تكرار). */
    fun fullSetMinusRecents(fullSet: List<String>): List<String> {
        val r = recents.keys.toSet()
        return fullSet.filter { !r.contains(it) }
    }

    fun clear(): Int {
        val n = recents.size
        recents.clear()
        return n
    }
}
