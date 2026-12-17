package com.veio.companion.data

/**
 * قياس استخدام التخزين للرفيق: تقسيم (مرفقات/سجلات/مؤقت) مع
 * إنذار عتبات وقرار تنظيف. أرقام مُمررة من الخارج — لا I/O هنا.
 */
class StorageUsageMeter(
    private val warnPercent: Int = 80,
    private val criticalPercent: Int = 95
) {
    data class Bucket(val name: String, var bytes: Long)

    private val buckets = linkedMapOf(
        "attachments" to Bucket("مرفقات", 0),
        "logs" to Bucket("سجلات", 0),
        "cache" to Bucket("مؤقت", 0)
    )
    private var quotaBytes: Long = 0

    fun setQuota(bytes: Long): Boolean {
        if (bytes <= 0) return false
        quotaBytes = bytes
        return true
    }

    fun add(bucket: String, bytes: Long): Boolean {
        val b = buckets[bucket] ?: return false
        if (bytes < 0) return false
        b.bytes += bytes
        return true
    }

    fun usedBytes(): Long = buckets.values.sumOf { it.bytes }

    fun percent(): Int {
        if (quotaBytes <= 0) return 0
        return ((usedBytes() * 100) / quotaBytes).toInt().coerceAtMost(100)
    }

    /** مستوى: ok / warn / critical. */
    fun level(): String {
        val p = percent()
        return when {
            p >= criticalPercent -> "critical"
            p >= warnPercent -> "warn"
            else -> "ok"
        }
    }

    /** مرشح التنظيف: أكبر دلو غير مرفقات. */
    fun cleanupCandidate(): String? =
        buckets.entries.filter { it.key != "attachments" }.maxByOrNull { it.value.bytes }?.key

    fun snapshot(): Map<String, Long> = buckets.mapValues { it.value.bytes }
}
