package com.veio.companion.data

/**
 * مواضع الاستماع: يحفظ آخر موضع لكل رسالة صوتية (لاستئناف لاحق) بحد
 * مغلق وتخطي المكتملة (~1% من النهاية تعتبر منتهية ولا تحفظ).
 */
class PlaybackPositionStore(
    private val maxEntries: Int = 100
) {
    private val positions = LinkedHashMap<String, Long>()
    private val totals = HashMap<String, Long>()

    /** يحفظ موضعًا: يعيد true إن حُفظ (المكتملة تُحذف ولا تحفظ). */
    fun save(id: String, positionMs: Long, totalMs: Long): Boolean {
        if (id.isBlank() || totalMs <= 0 || positionMs < 0) return false
        totals[id] = totalMs
        if (positionMs >= totalMs * 99 / 100) {
            positions.remove(id)
            return false
        }
        positions[id] = positionMs
        trim()
        return true
    }

    fun resumeFor(id: String): Long? = positions[id]

    fun clear(id: String) { positions.remove(id) }

    fun size(): Int = positions.size

    fun clearAll() = positions.clear()

    private fun trim() {
        while (positions.size > maxEntries) {
            val oldest = positions.keys.firstOrNull() ?: break
            positions.remove(oldest)
        }
    }
}
