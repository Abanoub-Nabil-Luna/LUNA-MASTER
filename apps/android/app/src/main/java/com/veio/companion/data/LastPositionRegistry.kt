package com.veio.companion.data

/**
 * سجل آخر مواضع التشغيل: لكل مرفق صوتي آخر موضع، حد سجل
 * محصور، وحذف المنتهي الصلاحية.
 */
class LastPositionRegistry(
    private val maxEntries: Int = 50,
    private val ttlMs: Long = 7L * 24 * 60 * 60 * 1000
) {
    private val positions = LinkedHashMap<String, Long>() // id -> positionMs
    private val stamps = HashMap<String, Long>()

    fun save(id: String, positionMs: Long, nowMs: Long): Boolean {
        if (id.isBlank() || positionMs < 0) return false
        positions[id] = positionMs
        stamps[id] = nowMs
        while (positions.size > maxEntries) {
            val oldest = positions.keys.firstOrNull() ?: break
            positions.remove(oldest)
            stamps.remove(oldest)
        }
        return true
    }

    fun load(id: String, nowMs: Long): Long? {
        val st = stamps[id] ?: return null
        if (nowMs - st > ttlMs) {
            positions.remove(id)
            stamps.remove(id)
            return null
        }
        return positions[id]
    }

    fun clear(id: String): Boolean {
        stamps.remove(id)
        return positions.remove(id) != null
    }

    fun size(): Int = positions.size

    fun sweepExpired(nowMs: Long): Int {
        val expired = stamps.filter { nowMs - it.value > ttlMs }.keys
        expired.forEach {
            positions.remove(it)
            stamps.remove(it)
        }
        return expired.size
    }
}
