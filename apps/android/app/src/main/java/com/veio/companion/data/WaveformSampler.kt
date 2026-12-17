package com.veio.companion.data

/**
 * عيّن الموجة الصوتية: تقليل عينات كثيرة إلى أعمدة عرض محصورة
 * (أقصى قيمة لكل دلو)، وقراءة موضع العمود الحالي أثناء التشغيل.
 */
class WaveformSampler(private val buckets: Int = 40) {
    init {
        require(buckets in 4..200) { "عدد أعمدة خارج النطاق" }
    }

    /** عينات خام (0..255) إلى قيم أعمدة (0..100). */
    fun compress(samples: List<Int>): List<Int> {
        if (samples.isEmpty()) return List(buckets) { 0 }
        val per = (samples.size + buckets - 1) / buckets
        return (0 until buckets).map { b ->
            val slice = samples.subList((b * per).coerceAtMost(samples.size), ((b + 1) * per).coerceAtMost(samples.size))
            if (slice.isEmpty()) 0 else (slice.max() * 100) / 255
        }
    }

    /** فهرس العمود عند موضع تشغيل معين. */
    fun bucketAt(positionMs: Long, durationMs: Long): Int {
        require(durationMs > 0) { "مدة غير صالحة" }
        val clamped = positionMs.coerceIn(0, durationMs)
        return ((clamped * buckets) / durationMs).toInt().coerceIn(0, buckets - 1)
    }

    /** نسبة الاملأ حتى موضع معين (0..100). */
    fun fillPercent(positionMs: Long, durationMs: Long): Int {
        require(durationMs > 0) { "مدة غير صالحة" }
        return ((positionMs.coerceIn(0, durationMs) * 100) / durationMs).toInt()
    }
}
