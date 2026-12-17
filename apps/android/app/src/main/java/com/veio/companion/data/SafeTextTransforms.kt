package com.veio.companion.data

/**
 * تحويلات نص آمنة للعرض: تطبيع مسافات، إزالة أحرف تحكم،
 * وقص ذكي عند حدود كلمة مع علامة متابعة.
 */
class SafeTextTransforms {
    fun normalize(text: String): String =
        text.replace(Regex("[\\u0000-\\u0008\\u000B\\u000C\\u000E-\\u001F]"), "")
            .replace(Regex("[ \\t]+"), " ")
            .trim()

    fun truncateAtWord(text: String, maxLen: Int): String {
        require(maxLen >= 4) { "طول قص غير منطقي" }
        val t = normalize(text)
        if (t.length <= maxLen) return t
        val cut = t.take(maxLen)
        val lastSpace = cut.lastIndexOf(' ')
        return if (lastSpace >= maxLen / 2) cut.take(lastSpace) + "…" else cut + "…"
    }

    fun firstLine(text: String): String =
        normalize(text).lineSequence().firstOrNull() ?: ""

    fun safeForBadge(text: String, maxLen: Int = 12): String =
        truncateAtWord(text, maxLen).replace("\n", " ")
}
