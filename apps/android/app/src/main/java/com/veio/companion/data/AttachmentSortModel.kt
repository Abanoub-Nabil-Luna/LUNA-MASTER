package com.veio.companion.data

/**
 * ترتيب المرفقات: حديث/حجم/اسم، اتجاه تصاعدي/تنازلي، وحد
 * صفحة للعرض التدريجي. لا فرز مستقر مكسور — مقارنات صريحة.
 */
class AttachmentSortModel {
    enum class Key { NEWEST, SIZE, NAME }
    enum class Dir { ASC, DESC }

    var key: Key = Key.NEWEST
        private set
    var dir: Dir = Dir.DESC
        private set

    fun setKey(k: Key) { key = k }
    fun toggleDir() { dir = if (dir == Dir.ASC) Dir.DESC else Dir.ASC }

    data class Item(val id: String, val name: String, val sizeBytes: Long, val atMs: Long)

    fun sort(items: List<Item>): List<Item> {
        val cmp: Comparator<Item> = when (key) {
            Key.NEWEST -> compareBy { it.atMs }
            Key.SIZE -> compareBy { it.sizeBytes }
            Key.NAME -> compareBy { it.name }
        }
        val base = if (dir == Dir.ASC) cmp else cmp.reversed()
        return items.sortedWith(base.thenBy { it.id }) // كسر التعادل بالمعرف دائمًا
    }

    fun page(items: List<Item>, index: Int, pageSize: Int): List<Item> {
        require(pageSize > 0) { "حجم صفحة غير صالح" }
        if (index < 0) return emptyList()
        return items.drop(index * pageSize).take(pageSize)
    }

    fun totalPages(total: Int, pageSize: Int): Int {
        require(pageSize > 0) { "حجم صفحة غير صالح" }
        if (total <= 0) return 0
        return (total + pageSize - 1) / pageSize
    }
}
