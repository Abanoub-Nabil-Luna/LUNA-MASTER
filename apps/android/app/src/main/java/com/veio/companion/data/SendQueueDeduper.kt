package com.veio.companion.data

/**
 * منع إرسال مكرر: بصمة نص الرسالة + الوجهة ضمن نافذة زمنية
 * تُرفض كتكرار، بسقف بصمات محصور. حماية من النقر المزدوج.
 */
class SendQueueDeduper(
    private val windowMs: Long = 10_000,
    private val maxEntries: Int = 200
) {
    private val seen = HashMap<String, Long>() // fingerprint -> lastAtMs

    fun fingerprint(text: String, to: String): String {
        var h = 1469598103934665603L
        for (c in (text + "|" + to)) h = (h xor c.code.toLong()) * 1099511628211L
        return (h).toString(16)
    }

    /** true = مسموح (سُجل)، false = تكرار خلال النافذة. */
    fun allow(text: String, to: String, nowMs: Long): Boolean {
        if (text.isBlank()) return false
        val fp = fingerprint(text, to)
        val last = seen[fp]
        if (last != null && nowMs - last < windowMs) return false
        seen[fp] = nowMs
        if (seen.size > maxEntries) {
            val oldest = seen.entries.minByOrNull { it.value }?.key
            if (oldest != null) seen.remove(oldest)
        }
        return true
    }

    fun reset() = seen.clear()

    fun size(): Int = seen.size
}
