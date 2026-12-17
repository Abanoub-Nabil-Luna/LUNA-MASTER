package com.veio.companion.data

/**
 * سجل أحداث مزامنة للعرض في الشاشة: أحداث بطوابع، مرشح
 * بنوع، حد عرض، ومسح. آخر N حدث فقط في الذاكرة.
 */
class SyncEventLog(private val capacity: Int = 100) {
    data class Ev(val id: Int, val kind: String, val detail: String, val atMs: Long)

    private val events = ArrayDeque<Ev>(capacity)
    private var nextId = 1

    fun log(kind: String, detail: String, atMs: Long): Boolean {
        if (kind.isBlank()) return false
        if (detail.length > 200) return false
        events.addLast(Ev(nextId++, kind, detail, atMs))
        while (events.size > capacity) events.removeFirst()
        return true
    }

    fun all(): List<Ev> = events.toList()

    fun filtered(kind: String?): List<Ev> =
        if (kind == null) all() else events.filter { it.kind == kind }

    fun kinds(): List<String> = events.map { it.kind }.distinct()

    fun size(): Int = events.size

    fun clear() = events.clear()

    fun lastError(): Ev? = events.lastOrNull { it.kind == "error" }
}
