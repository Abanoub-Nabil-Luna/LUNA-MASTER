package com.veio.companion.data

/**
 * اقتراحات إكمال مسودة: أوزان ثنائية (bigram) من رسائل سابقة،
 * أفضل 3 إكمالات لآخر كلمة، وبدون أي شبكة.
 */
class DraftSuggestionsModel {
    private val next = mutableMapOf<String, MutableMap<String, Int>>()

    fun learn(sentence: String): Boolean {
        val words = sentence.trim().split(Regex("\\s+")).filter { it.isNotBlank() }
        if (words.size < 2) return false
        for (i in 0 until words.size - 1) {
            val m = next.getOrPut(words[i]) { mutableMapOf() }
            m[words[i + 1]] = (m[words[i + 1]] ?: 0) + 1
        }
        return true
    }

    fun suggest(prefix: String, limit: Int = 3): List<String> {
        if (limit <= 0) return emptyList()
        val words = prefix.trim().split(Regex("\\s+")).filter { it.isNotBlank() }
        if (words.isEmpty()) return emptyList()
        val last = words.last()
        val m = next[last] ?: return emptyList()
        return m.entries.sortedByDescending { it.value }.take(limit).map { it.key }
    }

    fun forgetPair(a: String, b: String): Boolean {
        val m = next[a] ?: return false
        val removed = m.remove(b) != null
        if (m.isEmpty()) next.remove(a)
        return removed
    }

    fun vocabularySize(): Int = next.size

    fun clear() = next.clear()
}
