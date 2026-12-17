package com.veio.companion.data

/**
 * مطابقة متسامحة مع الأخطاء المطبعية: مسافة ليفنشتاين
 * بمصفوفة مقتصدة، وعتبة حسب طول الكلمة. محلي فقط.
 */
class TypoTolerantSearch(private val maxCandidates: Int = 5) {
    init { require(maxCandidates in 1..50) }

    fun distance(a: String, b: String): Int {
        if (a == b) return 0
        if (a.isEmpty()) return b.length
        if (b.isEmpty()) return a.length
        var prev = IntArray(b.length + 1) { it }
        val cur = IntArray(b.length + 1)
        for (i in 1..a.length) {
            cur[0] = i
            for (j in 1..b.length) {
                val cost = if (a[i - 1] == b[j - 1]) 0 else 1
                cur[j] = minOf(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost)
            }
            System.arraycopy(cur, 0, prev, 0, cur.size)
        }
        return prev[b.length]
    }

    /** عتبة مقبولة: كلمة قصيرة 0-1، متوسطة 1-2، طويلة 2-3. */
    fun threshold(word: String): Int = when {
        word.length <= 3 -> 1
        word.length <= 7 -> 2
        else -> 3
    }

    /** أقرب كلمات معجمة ضمن العتبة، مرتبة بالمسافة. */
    fun closest(word: String, vocabulary: Set<String>): List<String> {
        if (word.isBlank() || vocabulary.isEmpty()) return emptyList()
        val w = word.trim().lowercase()
        val th = threshold(w)
        return vocabulary.map { it.lowercase() }
            .filter { it != w && distance(w, it) <= th }
            .sortedBy { distance(w, it) }
            .distinct()
            .take(maxCandidates)
    }

    /** قرار: هل أعرض اقتراح «هل تقصد؟» */
    fun shouldSuggest(word: String, vocabulary: Set<String>): Boolean =
        closest(word, vocabulary).isNotEmpty()
}
