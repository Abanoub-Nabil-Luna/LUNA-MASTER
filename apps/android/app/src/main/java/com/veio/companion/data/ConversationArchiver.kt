package com.veio.companion.data

/**
 * أرشيف المحادثات: يخزن محادثات مغلقة (بلا نشاط) في قائمة أرشيف
 * بحد مغلق، مع بحث بالعنوان، وترميم عند الطلب. الأرشيف محلي فقط.
 */
class ConversationArchiver(
    private val maxArchived: Int = 50
) {
    data class Archived(
        val id: String,
        val title: String,
        val messageCount: Int,
        val archivedAtMs: Long
    )

    private val items = LinkedHashMap<String, Archived>()

    data class ArchiveResult(val ok: Boolean, val reason: String)

    /** يأرشف محادثة (تُزال من النشطة بافتراض المستدعي). */
    fun archive(id: String, title: String, messageCount: Int, atMs: Long): ArchiveResult = when {
        id.isBlank() -> ArchiveResult(false, "معرف فارغ")
        items.containsKey(id) -> ArchiveResult(false, "مؤرشفة مسبقًا")
        messageCount < 0 -> ArchiveResult(false, "عدد رسائل غير صالح")
        else -> {
            items[id] = Archived(id, cleanTitle(title), messageCount, atMs)
            trim()
            ArchiveResult(true, "مؤرشفة")
        }
    }

    /** يرمّم محادثة للأرشيف ويزيلها منه. */
    fun restore(id: String): Archived? = items.remove(id)

    fun all(): List<Archived> = items.values.sortedByDescending { it.archivedAtMs }

    fun search(term: String): List<Archived> {
        val t = term.trim()
        if (t.isEmpty()) return emptyList()
        return items.values.filter { it.title.contains(t, ignoreCase = true) }
    }

    fun count(): Int = items.size

    fun delete(id: String): Boolean = items.remove(id) != null

    private fun cleanTitle(t: String): String =
        t.trim().split(Regex("\\s+")).filter { it.isNotBlank() }.joinToString(" ").take(60)

    private fun trim() {
        while (items.size > maxArchived) {
            val oldest = items.entries.minByOrNull { it.value.archivedAtMs } ?: break
            items.remove(oldest.key)
        }
    }
}
