package com.veio.companion.data

/**
 * مخطط تنظيف محلي (نموذج): يقترح عناصر للحذف بحسب قاعدة
 * (أقدم أولًا، تجاهل المثبت)، حد تحرير مستهدف، وسقف حذف
 * لكل عملية. لا يحذف شيئًا فعليًا — يقترح فقط.
 */
class CleanupPlanner {
    data class Item(val id: String, val bytes: Long, val lastTs: Long, val pinned: Boolean)

    private val items = mutableListOf<Item>()

    fun add(item: Item): Boolean {
        if (item.id.isBlank() || items.any { it.id == item.id }) return false
        if (item.bytes < 0) return false
        items.add(item)
        return true
    }

    /** اقتراح حتى targetBytes: الأقدم غير المثبت أولًا،
     *  بحد أقصى maxCount عنصر. يعيد قائمة معرفات. */
    fun suggest(targetBytes: Long, maxCount: Int = 50): List<String> {
        if (targetBytes <= 0 || maxCount <= 0) return emptyList()
        var freed = 0L
        val plan = mutableListOf<String>()
        for (it in items.sortedBy { it.lastTs }) {
            if (freed >= targetBytes || plan.size >= maxCount) break
            if (it.pinned) continue
            plan.add(it.id)
            freed += it.bytes
        }
        return plan
    }

    /** إجمالي ما سيحرره الاقتراح. */
    fun freedBytesOf(ids: List<String>): Long =
        items.filter { it.id in ids }.sumOf { it.bytes }

    /** هل الاقتراح آمن؟ لا يلمس المثبت أبدًا. */
    fun isSafe(ids: List<String>): Boolean =
        items.none { it.id in ids && it.pinned }

    fun count(): Int = items.size

    fun remove(id: String): Boolean = items.removeAll { it.id == id }
}
