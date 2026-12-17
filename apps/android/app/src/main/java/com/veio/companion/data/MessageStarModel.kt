package com.veio.companion.data

/**
 * تمييز رسائل بنجمة (نموذج): نجمة/إزالة، تصفح المميزة
 * بترتيب زمني، سقف، وبحث نصي بسيط داخل المميزة.
 */
class MessageStarModel(private val capacity: Int = 500) {
    init { require(capacity in 10..5000) { "السعة 10..5000" } }

    data class Starred(val id: String, val convId: String, val text: String, val ts: Long)

    private val starred = LinkedHashMap<String, Starred>()

    fun star(id: String, text: String, ts: Long): Boolean {
        if (id.isBlank() || text.isBlank()) return false
        if (starred.containsKey(id)) return true // مميزة أصلًا = نجاح
        if (starred.size >= capacity) return false
        starred[id] = Starred(id, "", text.take(500), ts)
        return true
    }

    fun unstar(id: String): Boolean = starred.remove(id) != null

    fun isStarred(id: String): Boolean = starred.containsKey(id)

    /** المميزة بترتيب زمني (الأحدث أولًا افتراضيًا). */
    fun list(newestFirst: Boolean = true): List<Starred> {
        val l = starred.values.toList()
        return if (newestFirst) l.sortedByDescending { it.ts } else l.sortedBy { it.ts }
    }

    /** بحث نصي داخل المميزة فقط. */
    fun search(query: String): List<Starred> {
        val q = query.trim()
        if (q.isEmpty()) return emptyList()
        return starred.values.filter { it.text.contains(q) }.sortedByDescending { it.ts }
    }

    fun count(): Int = starred.size

    fun clear() = starred.clear()
}
