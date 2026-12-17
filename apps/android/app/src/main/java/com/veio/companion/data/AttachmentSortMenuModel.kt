package com.veio.companion.data

/**
 * قائمة فرز مرفقات (نموذج): مفاتيح فرز معروفة واتجاهات،
 * ترتيب مستقر، وتطبيق فعلي على قائمة مدخلات.
 */
class AttachmentSortMenuModel {
    enum class Key { DATE, NAME, SIZE, KIND }

    enum class Dir { ASC, DESC }

    data class Entry(val id: String, val name: String, val sizeBytes: Long,
                     val ts: Long, val kind: String)

    data class Choice(val key: Key = Key.DATE, val dir: Dir = Dir.DESC)

    private var choice = Choice()

    fun set(key: Key, dir: Dir): Boolean {
        choice = Choice(key, dir)
        return true
    }

    fun current(): Choice = choice.copy()

    /** تطبيق الفرز على قائمة (مستقر، بلا تعديل الأصل). */
    fun apply(entries: List<Entry>): List<Entry> {
        val cmp: Comparator<Entry> = when (choice.key) {
            Key.DATE -> compareBy { it.ts }
            Key.NAME -> compareBy { it.name }
            Key.SIZE -> compareBy { it.sizeBytes }
            Key.KIND -> compareBy { it.kind }
        }
        val sorted = if (choice.dir == Dir.ASC) entries.sortedWith(cmp)
        else entries.sortedWith(cmp.reversed())
        return sorted
    }

    /** وصف عربي للاختيار الحالي. */
    fun describe(): String {
        val k = when (choice.key) {
            Key.DATE -> "التاريخ"
            Key.NAME -> "الاسم"
            Key.SIZE -> "الحجم"
            Key.KIND -> "النوع"
        }
        val d = if (choice.dir == Dir.ASC) "تصاعدي" else "تنازلي"
        return "فرز حسب " + k + " — " + d
    }
}
