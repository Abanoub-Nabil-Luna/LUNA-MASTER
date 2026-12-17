package com.veio.companion.data

/**
 * معرض مرفقات محلي (نموذج): شبكة مرتبة بالتاريخ، مرشح
 * بالنوع، اختيار متعدد بسقف، وحساب حجم المحدد.
 */
class AttachmentGalleryModel {
    data class Entry(val id: String, val kind: String, val name: String,
                     val bytes: Long, val ts: Long)

    private val entries = mutableListOf<Entry>()
    private val selected = LinkedHashSet<String>()
    private val maxSelected = 20

    fun add(id: String, kind: String, name: String, bytes: Long, ts: Long): Boolean {
        if (id.isBlank() || entries.any { it.id == id }) return false
        if (bytes < 0) return false
        entries.add(Entry(id, kind, name, bytes, ts))
        return true
    }

    /** شبكة بترتيب زمني تنازلي (الأحدث أولًا) مع مرشح نوع اختياري. */
    fun grid(kind: String? = null): List<Entry> =
        entries.filter { kind == null || it.kind == kind }.sortedByDescending { it.ts }

    fun toggleSelect(id: String): Boolean {
        if (entries.none { it.id == id }) return false
        if (selected.contains(id)) { selected.remove(id); return true }
        if (selected.size >= maxSelected) return false
        selected.add(id)
        return true
    }

    fun selectedIds(): List<String> = selected.toList()

    fun selectedBytes(): Long =
        entries.filter { it.id in selected }.sumOf { it.bytes }

    fun clearSelection() = selected.clear()

    fun size(): Int = entries.size
}
