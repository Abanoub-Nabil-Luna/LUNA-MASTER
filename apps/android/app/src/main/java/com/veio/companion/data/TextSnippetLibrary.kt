package com.veio.companion.data

/**
 * مكتبة مقاطع نصية (نموذج): قصاصات جاهزة بمعرفات، فئات،
 * بحث بالكلمة، حد طول، وإحصاء استخدام. بلا شبكة.
 */
class TextSnippetLibrary {
    data class Snippet(val id: String, val category: String, val body: String)

    private val items = mutableListOf<Snippet>()
    private val useCounts = mutableMapOf<String, Int>()

    fun add(id: String, category: String, body: String): Boolean {
        if (id.isBlank() || body.isBlank()) return false
        if (items.any { it.id == id }) return false
        if (body.length > 500) return false
        items.add(Snippet(id, category.ifBlank { "عام" }, body.trim()))
        return true
    }

    fun find(id: String): Snippet? = items.firstOrNull { it.id == id }

    /** استير قصاصة: يزيد عدّاد الاستخدام. */
    fun use(id: String): String? {
        val s = find(id) ?: return null
        useCounts[id] = (useCounts[id] ?: 0) + 1
        return s.body
    }

    fun useCount(id: String): Int = useCounts[id] ?: 0

    fun search(query: String): List<Snippet> {
        val q = query.trim()
        if (q.isEmpty()) return emptyList()
        return items.filter { it.body.contains(q) || it.category.contains(q) }
    }

    fun byCategory(category: String): List<Snippet> =
        items.filter { it.category == category }

    fun categories(): List<String> = items.map { it.category }.distinct()

    fun size(): Int = items.size

    fun remove(id: String): Boolean = items.removeAll { it.id == id }
}
