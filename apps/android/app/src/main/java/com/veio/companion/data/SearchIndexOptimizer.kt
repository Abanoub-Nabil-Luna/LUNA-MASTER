package com.veio.companion.data

/**
 * محسّن فهرس بحث محلي: إحصاءات استعلام، اقتراح ضغط،
 * وتقليم مدخلات بلا استخدام. أرقام فقط، بلا شبكة.
 */
class SearchIndexOptimizer {
    data class TermStat(var hits: Int = 0, var lastUsedTs: Long = 0L)

    private val terms = linkedMapOf<String, TermStat>()

    fun record(term: String, ts: Long): Boolean {
        val t = term.trim()
        if (t.isEmpty() || t.length > 64) return false
        val s = terms.getOrPut(t.lowercase()) { TermStat() }
        s.hits += 1
        s.lastUsedTs = ts
        return true
    }

    fun hits(term: String): Int = terms[term.trim().lowercase()]?.hits ?: 0

    /** شائع = استُخدم على الأقل N مرة. */
    fun popular(minHits: Int = 3): List<String> =
        terms.filter { it.value.hits >= minHits }.keys.toList()

    /** مرشحو الحذف: لم تُستخدم منذ maxAgeTs. */
    fun stale(nowTs: Long, maxAgeTs: Long): List<String> =
        terms.filter { nowTs - it.value.lastUsedTs > maxAgeTs }.keys.toList()

    fun prune(nowTs: Long, maxAgeTs: Long): Int {
        val victims = stale(nowTs, maxAgeTs)
        for (v in victims) terms.remove(v)
        return victims.size
    }

    fun size(): Int = terms.size

    fun clear() = terms.clear()
}
