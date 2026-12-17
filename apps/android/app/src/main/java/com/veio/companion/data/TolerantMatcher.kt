package com.veio.companion.data

/**
 * مطابقة نصية متسامحة: تجاهل تشكيل بسيط وتوحيد ألف/همزات،
 * ودرجة تطابق (بداية > احتواء > تقارب أحرف بسيط).
 */
class TolerantMatcher {
    fun fold(text: String): String =
        text.lowercase()
            .replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
            .replace('ة', 'ه')
            .replace(Regex("[\\u064B-\\u065F]"), "") // تشكيل

    enum class Score { NONE, FUZZY, CONTAINS, PREFIX }

    fun score(query: String, target: String): Score {
        val q = fold(query)
        val t = fold(target)
        if (q.isEmpty() || t.isEmpty()) return Score.NONE
        if (t.startsWith(q)) return Score.PREFIX
        if (t.contains(q)) return Score.CONTAINS
        // تقارب بسيط: كل أحرف الاستعلام بترتيبها في الهدف
        var i = 0
        for (c in t) {
            if (i < q.length && c == q[i]) i++
        }
        return if (i == q.length) Score.FUZZY else Score.NONE
    }

    fun best(query: String, targets: List<String>): String? =
        targets.maxByOrNull { score(query, it).ordinal.takeIf { o -> o > 0 } ?: -1 }
            ?.takeIf { score(query, it) != Score.NONE }
}
