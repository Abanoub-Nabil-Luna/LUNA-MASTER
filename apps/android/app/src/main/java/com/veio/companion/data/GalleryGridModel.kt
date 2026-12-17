package com.veio.companion.data

/**
 * شبكة معرض المرفقات: توزيع عناصر على أعمدة محصورة (2-4)،
 * مواضع خلايا، واختيار متعدد بسقف، وتمييز العنصر المحدد أخيرًا.
 */
class GalleryGridModel(private var columns: Int = 3) {
    init {
        require(columns in 2..4) { "أعمدة خارج النطاق" }
    }

    data class Cell(val index: Int, val row: Int, val col: Int)

    fun setColumns(c: Int): Boolean {
        if (c !in 2..4) return false
        columns = c
        return true
    }

    fun columnsValue(): Int = columns

    fun layout(itemCount: Int): List<Cell> {
        require(itemCount >= 0) { "عدد سالب" }
        return (0 until itemCount).map { i -> Cell(i, i / columns, i % columns) }
    }

    fun rowsFor(itemCount: Int): Int = if (itemCount <= 0) 0 else (itemCount + columns - 1) / columns

    // اختيار متعدد بسقف
    private val selected = LinkedHashSet<String>()
    private var maxSelection = 12

    fun setMaxSelection(n: Int): Boolean {
        if (n <= 0) return false
        maxSelection = n
        return true
    }

    fun toggle(id: String): Boolean {
        if (selected.contains(id)) { selected.remove(id); return true }
        if (selected.size >= maxSelection) return false
        selected.add(id)
        return true
    }

    fun selection(): List<String> = selected.toList()

    fun lastSelected(): String? = selected.lastOrNull()

    fun clearSelection() = selected.clear()
}
