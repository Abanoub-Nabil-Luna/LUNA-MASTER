package com.veio.companion.data

/**
 * مسودات نص لكل محادثة: تخزين محصور (عدد وطول)، طابع آخر
 * تعديل، وحذف عند الإرسال. بلا ملفات — في الذاكرة.
 */
class DraftPersistenceModel(
    private val maxDrafts: Int = 50,
    private val maxLen: Int = 2_000
) {
    private val drafts = LinkedHashMap<String, String>()
    private val stamps = HashMap<String, Long>()

    fun save(convId: String, text: String, nowMs: Long): Boolean {
        if (convId.isBlank()) return false
        if (text.length > maxLen) return false
        if (!drafts.containsKey(convId) && drafts.size >= maxDrafts) {
            val oldest = stamps.entries.minByOrNull { it.value }?.key ?: return false
            drafts.remove(oldest)
            stamps.remove(oldest)
        }
        drafts[convId] = text
        stamps[convId] = nowMs
        return true
    }

    fun load(convId: String): String? = drafts[convId]

    fun clear(convId: String): Boolean {
        stamps.remove(convId)
        return drafts.remove(convId) != null
    }

    fun size(): Int = drafts.size

    fun lastEdited(convId: String): Long? = stamps[convId]

    fun nonEmptyCount(): Int = drafts.values.count { it.isNotBlank() }
}
