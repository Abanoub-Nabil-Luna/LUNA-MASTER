package com.veio.companion.data

/**
 * بحث محلي في محفوظات الشات: بلا فهرس خارجي ولا خدمة سحابية —
 * تطبيع عربي بسيط (همزات/تشكيل/ألف متطرفة) + حدود نتيجة مغلقة.
 */
class MessageSearchModel(
    private val maxResults: Int = 50,
    private val maxQueryChars: Int = 60,
    private val contextChars: Int = 40
) {
    data class Hit(
        val messageIndex: Int,
        val text: String,
        val atMs: Long,
        val matchedTerm: String
    )

    /** تطبيع عربي: إزالة التشكيل، توحيد الهمزات، إسقاط ألف التأنيث الطرفية. */
    fun normalize(s: String): String {
        val noTashkeel = s.replace(Regex("[\\u064B-\\u065F\\u0670]"), "")
        return noTashkeel
            .replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
            .replace('ة', 'ه')
            .replace('ى', 'ي')
            .trim()
    }

    /** استعلام نظيف: قص، بلا أسطر جديدة. */
    fun cleanQuery(q: String): String =
        normalize(q.replace('\n', ' ').trim()).take(maxQueryChars)

    /**
     * يبحث في رسائل محملة (نص، زمن) عن كل مصطلح من الاستعلام —
     * الأحدث أولًا، بحد النتائج، مع مقطع سياق حول أول تطابق.
     */
    fun search(query: String, messages: List<Pair<String, Long>>): List<Hit> {
        val q = cleanQuery(query)
        if (q.isBlank()) return emptyList()
        val terms = q.split(' ').filter { it.isNotBlank() }.distinct()
        val hits = mutableListOf<Hit>()
        for ((idx, pair) in messages.withIndex()) {
            val (text, at) = pair
            val norm = normalize(text)
            val matched = terms.firstOrNull { norm.contains(it) } ?: continue
            val start = maxOf(0, norm.indexOf(matched) - contextChars / 2)
            val end = minOf(norm.length, start + contextChars)
            val context = (if (start > 0) "…" else "") + norm.substring(start, end) + (if (end < norm.length) "…" else "")
            hits.add(Hit(idx, context, at, matched))
            if (hits.size >= maxResults) break
        }
        return hits.sortedByDescending { it.atMs }
    }

    /** إحصاء سريع: كم رسالة فيها أي مصطلح. */
    fun countMatches(query: String, messages: List<Pair<String, Long>>): Int {
        val q = cleanQuery(query)
        if (q.isBlank()) return 0
        val terms = q.split(' ').filter { it.isNotBlank() }
        return messages.count { (messageText, _) ->
            val normalized = normalize(messageText)
            terms.any { term -> normalized.contains(term) }
        }
    }
}
