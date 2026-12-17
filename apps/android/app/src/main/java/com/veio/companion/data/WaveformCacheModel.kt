package com.veio.companion.data

/**
 * ذاكرة تخزين موجات صوتية: عيّنات طويلة تُختزل إلى عدد أعمدة
 * ثابت للرسم، مع حد أقصى للمدة وعدد القنوات 1.
 */
class WaveformCacheModel(private val columns: Int = 48) {
    init { require(columns in 8..256) { "عدد الأعمدة يجب أن يكون بين 8 و256" } }

    private val cache = mutableMapOf<String, IntArray>()

    /** اختزال العيّنات إلى أعمدة بالقيمة المطلقة القصوى لكل نطاق. */
    fun downsample(samples: ShortArray): IntArray {
        if (samples.isEmpty()) return IntArray(columns)
        val out = IntArray(columns)
        val bucket = samples.size.toDouble() / columns
        for (c in 0 until columns) {
            val start = (c * bucket).toInt()
            val end = (((c + 1) * bucket).toInt()).coerceAtMost(samples.size)
            var peak = 0
            for (i in start until end) {
                val v = kotlin.math.abs(samples[i].toInt())
                if (v > peak) peak = v
            }
            out[c] = peak
        }
        return out
    }

    fun put(id: String, samples: ShortArray): Boolean {
        if (id.isBlank()) return false
        cache[id] = downsample(samples)
        return true
    }

    fun get(id: String): IntArray? = cache[id]

    fun remove(id: String): Boolean = cache.remove(id) != null

    fun size(): Int = cache.size

    /** تطبيع الأعمدة إلى 0..100 للرسم. */
    fun normalized(id: String): IntArray? {
        val a = cache[id] ?: return null
        val max = a.max()
        if (max == 0) return IntArray(a.size)
        return IntArray(a.size) { (a[it] * 100) / max }
    }

    fun clear() = cache.clear()
}
