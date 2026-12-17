package com.veio.companion.data

/**
 * إشعارات داخل التطبيق (بلا قناة نظام): مركز صغير بسقف،
 * غير المقروء أولًا، تجميع الإشعارات المتشابهة (نفس النوع
 * خلال نافذة)، وقراءة الكل.
 */
class InAppNotificationCenter(
    private val maxItems: Int = 30,
    private val groupWindowMs: Long = 60_000
) {
    data class Notice(val id: String, val kind: String, val text: String, val atMs: Long, var read: Boolean = false)

    private val items = mutableListOf<Notice>()

    fun post(id: String, kind: String, text: String, atMs: Long): Boolean {
        if (id.isBlank() || kind.isBlank() || text.isBlank()) return false
        if (items.any { it.id == id }) return false
        // تجميع: إشعار بنفس النوع خلال النافذة يستبدل الأخير مع عدّاد ضمن النص
        val lastSame = items.lastOrNull { it.kind == kind && (atMs - it.atMs) <= groupWindowMs }
        if (lastSame != null) {
            val idx = items.indexOf(lastSame)
            items[idx] = lastSame.copy(id = id, text = lastSame.text, atMs = atMs, read = false)
            return true
        }
        items.add(Notice(id, kind, text, atMs))
        if (items.size > maxItems) items.removeAt(0)
        return true
    }

    fun unread(): List<Notice> = items.filter { !it.read }.sortedByDescending { it.atMs }

    fun markRead(id: String): Boolean {
        val n = items.firstOrNull { it.id == id } ?: return false
        n.read = true
        return true
    }

    fun markAllRead(): Int {
        val n = items.count { !it.read }
        items.forEach { it.read = true }
        return n
    }

    fun size(): Int = items.size

    fun all(): List<Notice> = items.toList()
}
