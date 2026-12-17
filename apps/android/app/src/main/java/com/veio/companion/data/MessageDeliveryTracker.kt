package com.veio.companion.data

/**
 * متتبع تسليم الرسائل: حالة كل رسالة صادرة (مُرسلة→مُستلمة→مقروءة)
 * بأزمنة، مع مهلة "يبدو واصلاً" و"يبدو ضائعًا". القرار مغلق —
 * التأكيد الحقيقي يأتي من الخادم، هنا تدير الحالة.
 */
class MessageDeliveryTracker(
    private val staleAfterMs: Long = 2 * 60_000,
    private val lostAfterMs: Long = 10 * 60_000,
    private val maxTracked: Int = 200
) {
    enum class Status { SENT, DELIVERED, READ, STALE, LOST }

    data class Entry(
        val id: String,
        val status: Status,
        val sentAtMs: Long,
        val deliveredAtMs: Long?,
        val readAtMs: Long?
    )

    private val entries = LinkedHashMap<String, Entry>()

    fun markSent(id: String, atMs: Long): Boolean {
        if (id.isBlank()) return false
        entries[id] = Entry(id, Status.SENT, atMs, null, null)
        trim()
        return true
    }

    fun markDelivered(id: String, atMs: Long): Boolean {
        val e = entries[id] ?: return false
        if (e.status != Status.SENT) return false
        entries[id] = e.copy(status = Status.DELIVERED, deliveredAtMs = atMs)
        return true
    }

    fun markRead(id: String, atMs: Long): Boolean {
        val e = entries[id] ?: return false
        if (e.status == Status.READ || e.status == Status.LOST) return false
        entries[id] = e.copy(status = Status.READ, readAtMs = atMs, deliveredAtMs = e.deliveredAtMs ?: atMs)
        return true
    }

    fun markLost(id: String): Boolean {
        val e = entries[id] ?: return false
        if (e.status == Status.READ) return false
        entries[id] = e.copy(status = Status.LOST)
        return true
    }

    fun statusOf(id: String): Status? = entries[id]?.status

    /** فحص دوري: رسائل SENT قديمة تتحول STALE ثم LOST. */
    fun sweep(nowMs: Long): Int {
        var changed = 0
        for ((k, e) in entries) {
            if (e.status == Status.SENT) {
                val age = nowMs - e.sentAtMs
                if (age >= lostAfterMs) { entries[k] = e.copy(status = Status.LOST); changed++ }
                else if (age >= staleAfterMs) { entries[k] = e.copy(status = Status.STALE); changed++ }
            }
        }
        return changed
    }

    fun lostIds(): List<String> = entries.values.filter { it.status == Status.LOST }.map { it.id }

    fun all(): List<Entry> = entries.values.toList()

    fun size(): Int = entries.size

    private fun trim() {
        while (entries.size > maxTracked) {
            val oldest = entries.keys.firstOrNull() ?: break
            entries.remove(oldest)
        }
    }
}
