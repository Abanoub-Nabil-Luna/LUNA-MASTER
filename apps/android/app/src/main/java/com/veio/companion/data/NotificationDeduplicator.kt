package com.veio.companion.data

import java.security.MessageDigest

/**
 * مزيل تكرار الإشعارات (نظام #21).
 *
 * الخادم المحلي قد يعيد إشعارًا نفسه (سباق، إعادة اتصال). يحسب الرفيق بصمة
 * ثابتة (SHA-256) لحقل الإشعار الجوهرية بعد تطبيع المسافات، ويرفض التكرار
 * داخل نافذة زمنية قصيرة. سجل البصمات LRU بسعة صريحة حتى لا ينمو بلا حد.
 *
 * لا شبكة ولا تخزين دائم: الحالة في الذاكرة فقط وتضيع مع العملية — هذا
 * مقصود (التكرار المزمن يُعالج في الخادم لا هنا).
 */
class NotificationDeduplicator(
    private val windowMs: Long = 120_000L,
    private val capacity: Int = 256,
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    init {
        require(windowMs > 0) { "النافذة يجب أن تكون موجبة" }
        require(capacity > 0) { "السعة يجب أن تكون موجبة" }
    }

    private class Entry(val fingerprint: String, var atMs: Long)

    private val order = ArrayDeque<Entry>()
    private val index = HashMap<String, Entry>()

    /**
     * بصمة ثابتة لمحتوى إشعار (عنوان + متن + مصدر): تطبيع المسافات ثم
     * SHA-256 hex صغير. نصوص متطابقة منطقيًا تُنتج البصمة نفسها.
     */
    fun fingerprint(title: String, body: String = "", source: String = ""): String {
        val normalized = (normalize(title) + "\u0000" + normalize(body) + "\u0000" + normalize(source))
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(normalized.toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { String.format("%02x", it) }
    }

    /** هل هذه البصمة شوهدت خلال النافذة؟ (بدون تسجيل) */
    @Synchronized
    fun seenWithinWindow(fp: String): Boolean {
        val now = clock()
        evictExpired(now)
        val entry = index[fp] ?: return false
        return now - entry.atMs < windowMs
    }

    /** تسجيل بصمة جديدة (أو تحديث وقت نظيرها) مع طرد الأقدم عند امتلاء السعة. */
    @Synchronized
    fun record(fp: String) {
        val now = clock()
        evictExpired(now)
        val existing = index[fp]
        if (existing != null) {
            existing.atMs = now
            order.remove(existing)
            order.addLast(existing)
            return
        }
        val entry = Entry(fp, now)
        index[fp] = entry
        order.addLast(entry)
        while (order.size > capacity) {
            val oldest = order.removeFirst()
            index.remove(oldest.fingerprint)
        }
    }

    /** القرار المركب: true = إشعار مكرر يجب إسقاطه. يسجل عند الأصل. */
    fun isDuplicate(title: String, body: String = "", source: String = ""): Boolean {
        val fp = fingerprint(title, body, source)
        if (seenWithinWindow(fp)) return true
        record(fp)
        return false
    }

    @Synchronized
    fun size(): Int {
        evictExpired(clock())
        return order.size
    }

    @Synchronized
    fun clear() {
        order.clear()
        index.clear()
    }

    // ---------- الداخلية ----------

    private fun evictExpired(now: Long) {
        while (order.isNotEmpty() && now - order.first().atMs >= windowMs) {
            val oldest = order.removeFirst()
            if (index[oldest.fingerprint] === oldest) index.remove(oldest.fingerprint)
        }
    }

    private fun normalize(text: String): String = text.trim().replace(Regex("\\s+"), " ")
}
