package com.veio.companion.data

/**
 * تجميع تقدم مزامنة عدة دفعات: كل دفعة لها وزن (عدد بنود)،
 * التقدم الكلي بالبايت/البنود، وانتهاء عند اكتمال الجميع.
 */
class SyncProgressAggregator {
    data class Part(val id: String, val totalBytes: Long)

    private val parts = LinkedHashMap<String, Part>()
    private val doneBytes = HashMap<String, Long>()

    fun addPart(id: String, totalBytes: Long): Boolean {
        if (id.isBlank() || totalBytes <= 0) return false
        if (parts.containsKey(id)) return false
        parts[id] = Part(id, totalBytes)
        return true
    }

    fun reportProgress(id: String, bytes: Long): Boolean {
        val p = parts[id] ?: return false
        if (bytes < 0 || bytes > p.totalBytes) return false
        doneBytes[id] = bytes
        return true
    }

    fun completePart(id: String): Boolean {
        val p = parts[id] ?: return false
        doneBytes[id] = p.totalBytes
        return true
    }

    fun overallPercent(): Int {
        val total = parts.values.sumOf { it.totalBytes }
        if (total == 0L) return 0
        val done = parts.keys.sumOf { doneBytes[it] ?: 0L }
        return ((done * 100) / total).toInt().coerceIn(0, 100)
    }

    fun isComplete(): Boolean =
        parts.isNotEmpty() && parts.keys.all { (doneBytes[it] ?: 0L) >= (parts[it]?.totalBytes ?: 1L) }

    fun remainingBytes(): Long =
        parts.values.sumOf { it.totalBytes } - parts.keys.sumOf { doneBytes[it] ?: 0L }

    fun partCount(): Int = parts.size

    fun clear() {
        parts.clear()
        doneBytes.clear()
    }
}
