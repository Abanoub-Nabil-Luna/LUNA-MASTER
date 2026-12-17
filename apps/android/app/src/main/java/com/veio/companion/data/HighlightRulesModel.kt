package com.veio.companion.data

/**
 * قواعد تمييز نتائج البحث: أزواج (بداية، نهاية) للمقاطع
 * المطابقة داخل سطر عرض، بحد أقصى للتمييز لكل سطر.
 */
class HighlightRulesModel(private val maxHighlights: Int = 5) {
    data class Span(val start: Int, val end: Int)

    fun spans(line: String, term: String): List<Span> {
        if (term.isBlank() || line.isBlank()) return emptyList()
        val out = mutableListOf<Span>()
        var from = 0
        val lower = line.lowercase()
        val t = term.lowercase()
        while (out.size < maxHighlights) {
            val i = lower.indexOf(t, from)
            if (i < 0) break
            out.add(Span(i, i + t.length))
            from = i + t.length
        }
        return out
    }

    /** هل يبقى السطر قابلًا للعرض بعد التمييز (طول معقول)؟ */
    fun displayable(line: String): Boolean = line.length in 1..300

    /** نص سطر مقصوص حول أول تمييز بسياق محصور. */
    fun contextAround(line: String, span: Span?, context: Int = 30): String {
        if (span == null) return line.take(context * 2)
        val s = (span.start - context).coerceAtLeast(0)
        val e = (span.end + context).coerceAtMost(line.length)
        val prefix = if (s > 0) "…" else ""
        val suffix = if (e < line.length) "…" else ""
        return prefix + line.substring(s, e) + suffix
    }
}
