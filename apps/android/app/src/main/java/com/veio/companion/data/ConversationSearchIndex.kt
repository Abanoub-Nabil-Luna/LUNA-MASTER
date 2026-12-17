package com.veio.companion.data

/**
 * فهرس بحث محلي للمحادثات: بناء فهرس كلمات من العناوين،
 * استعلام بحد نتائج، وتقسيم كل-الكلمات (AND). لا تخزين
 * خارجي ولا شبكة — في الذاكرة فقط.
 */
class ConversationSearchIndex(
    private val maxTermsPerItem: Int = 32,
    private val maxResults: Int = 50
) {
    private val index = HashMap<String, MutableSet<String>>() // term -> itemIds
    private val titles = HashMap<String, String>()

    fun add(itemId: String, title: String) {
        if (itemId.isBlank() || title.isBlank()) return
        titles[itemId] = title
        val terms = tokenize(title).take(maxTermsPerItem)
        for (t in terms) index.getOrPut(t) { HashSet() }.add(itemId)
    }

    fun remove(itemId: String) {
        titles.remove(itemId)
        for ((_, set) in index) set.remove(itemId)
    }

    /** كل الكلمات يجب أن توجد (AND)؛ حد نتائج محصور. */
    fun query(raw: String): List<String> {
        val terms = tokenize(raw)
        if (terms.isEmpty()) return emptyList()
        var acc: Set<String>? = null
        for (t in terms) {
            val hits = index[t] ?: return emptyList()
            acc = if (acc == null) hits else acc.intersect(hits)
            if (acc.isEmpty()) return emptyList()
        }
        return (acc ?: emptySet()).sorted().take(maxResults)
    }

    fun titleOf(itemId: String): String? = titles[itemId]

    fun size(): Int = titles.size

    fun termCount(): Int = index.size

    companion object {
        /** تقسيم نص إلى كلمات صغيرة (تطبيع بسيط بلا مكتبات). */
        fun tokenize(text: String): List<String> =
            text.lowercase()
                .split(Regex("[^\\p{L}\\p{N}]+"))
                .filter { it.length >= 2 }
                .distinct()
    }
}
