package com.veio.companion.data

/**
 * مقدّر تخزين محلي (نموذج): أوزان فئات المحتوى، إجمالي،
 * نسبة لكل فئة، وتنسيق حجم مقروء بالعربية. أرقام ممررة فقط.
 */
class StorageEstimator {
    data class Category(val id: String, val bytes: Long)

    private val categories = linkedMapOf<String, Long>()

    fun set(id: String, bytes: Long): Boolean {
        if (id.isBlank() || bytes < 0) return false
        categories[id] = bytes
        return true
    }

    fun totalBytes(): Long = categories.values.sum()

    /** نسبة فئة من الإجمالي 0..100 (0 إن الإجمالي صفر). */
    fun percentOf(id: String): Int {
        val total = totalBytes()
        if (total == 0L) return 0
        val b = categories[id] ?: return 0
        return ((b * 100) / total).toInt()
    }

    fun largest(): String? =
        categories.maxByOrNull { it.value }?.takeIf { it.value > 0 }?.key

    /** حجم مقروء: بايت/كيلوبايت/ميغابايت/غيغابايت. */
    fun humanReadable(bytes: Long): String {
        if (bytes < 0) return "؟"
        if (bytes < 1024) return bytes.toString() + " بايت"
        val kb = bytes / 1024.0
        if (kb < 1024) return String.format("%.1f كيلوبايت", kb)
        val mb = kb / 1024.0
        if (mb < 1024) return String.format("%.1f ميغابايت", mb)
        return String.format("%.2f غيغابايت", mb / 1024.0)
    }

    fun categoryIds(): List<String> = categories.keys.toList()
}
