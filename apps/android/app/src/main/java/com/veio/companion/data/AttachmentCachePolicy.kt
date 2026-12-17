package com.veio.companion.data

/**
 * سياسة ذاكرة المرفقات المؤقتة: سقف بالبايت وعدد، طرد الأقدم
 * المستخدم، وحماية عناصر مثبتة من الطرد. قرار الطرد مغلق.
 */
class AttachmentCachePolicy(
    private val maxBytes: Long = 100L * 1024 * 1024,
    private val maxItems: Int = 200
) {
    data class Entry(val id: String, val bytes: Long, val lastUsedMs: Long, val pinned: Boolean)

    private val entries = LinkedHashMap<String, Entry>()

    fun put(id: String, bytes: Long, nowMs: Long, pinned: Boolean = false): Boolean {
        if (id.isBlank() || bytes <= 0) return false
        if (bytes > maxBytes) return false
        entries[id] = Entry(id, bytes, nowMs, pinned)
        touch(id, nowMs)
        evict()
        return true
    }

    fun touch(id: String, nowMs: Long) {
        val e = entries[id] ?: return
        entries[id] = e.copy(lastUsedMs = nowMs)
    }

    fun get(id: String): Entry? = entries[id]

    fun remove(id: String): Boolean = entries.remove(id) != null

    /** طرد الأقدم غير المثبت حتى الرجوع تحت السقوف. */
    fun evict(): List<String> {
        val evicted = mutableListOf<String>()
        var currentBytes = entries.values.sumOf { it.bytes }
        val byAge = entries.values.filter { !it.pinned }.sortedBy { it.lastUsedMs }
        var i = 0
        while ((currentBytes > maxBytes || entries.size > maxItems) && i < byAge.size) {
            val victim = byAge[i++]
            if (entries.remove(victim.id) != null) {
                currentBytes -= victim.bytes
                evicted.add(victim.id)
            }
        }
        return evicted
    }

    fun totalBytes(): Long = entries.values.sumOf { it.bytes }

    fun size(): Int = entries.size
}
