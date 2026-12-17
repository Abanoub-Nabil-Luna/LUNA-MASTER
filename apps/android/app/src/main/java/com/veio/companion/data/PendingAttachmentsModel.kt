package com.veio.companion.data

/**
 * مرفقات معلقة قبل الإرسال: تُجمع في صف مع تحرير (إزالة)
 * وإجمالي حجم، وسقف إجمالي يمنع تجاوز، وترتيب ثابت.
 */
class PendingAttachmentsModel(private val maxTotalBytes: Long = 50L * 1024 * 1024) {
    data class Pending(val id: String, val name: String, val sizeBytes: Long)

    private val items = mutableListOf<Pending>()

    fun add(id: String, name: String, sizeBytes: Long): Boolean {
        if (id.isBlank() || name.isBlank() || sizeBytes <= 0) return false
        if (items.any { it.id == id }) return false
        if (totalBytes() + sizeBytes > maxTotalBytes) return false
        items.add(Pending(id, name, sizeBytes))
        return true
    }

    fun remove(id: String): Boolean = items.removeAll { it.id == id }

    fun all(): List<Pending> = items.toList()

    fun totalBytes(): Long = items.sumOf { it.sizeBytes }

    fun count(): Int = items.size

    fun clear() = items.clear()

    fun remainingBytes(): Long = maxTotalBytes - totalBytes()

    fun canAdd(sizeBytes: Long): Boolean =
        sizeBytes > 0 && totalBytes() + sizeBytes <= maxTotalBytes
}
