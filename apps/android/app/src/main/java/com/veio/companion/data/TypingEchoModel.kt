package com.veio.companion.data

/**
 * صدى مؤشر كتابة (نموذج): عرض «يكتب الآن» محليًا مع
 * تهدئة عرض، حد محادثات ظاهرة، ومنع وميض متكرر.
 */
class TypingEchoModel(private val minVisibleMs: Long = 1_500) {
    init { require(minVisibleMs in 100..10_000) { "أدنى ظهور 100ms..10s" } }

    data class Echo(val convId: String, val showFromTs: Long, val hideAtTs: Long)

    private val visible = LinkedHashMap<String, Echo>()

    /** عرض مؤشر: يمدد زمن الإخفاء إن ظاهر أصلًا (بلا وميض). */
    fun show(convId: String, nowMs: Long, ttlMs: Long): Boolean {
        if (convId.isBlank() || ttlMs < 500) return false
        val cur = visible[convId]
        if (cur != null) {
            visible[convId] = cur.copy(hideAtTs = maxOf(cur.hideAtTs, nowMs + ttlMs))
            return false // كان ظاهرًا — لا حدث جديد
        }
        if (visible.size >= 20) removeOldest()
        visible[convId] = Echo(convId, nowMs, nowMs + maxOf(ttlMs, minVisibleMs))
        return true
    }

    private fun removeOldest() {
        val oldest = visible.entries.minByOrNull { it.value.showFromTs }
        if (oldest != null) visible.remove(oldest.key)
    }

    /** إخفاء عند مهلة أو وصول رسالة. */
    fun hide(convId: String, nowMs: Long): Boolean {
        val cur = visible[convId] ?: return false
        if (nowMs >= cur.hideAtTs || nowMs - cur.showFromTs >= minVisibleMs) {
            visible.remove(convId)
            return true
        }
        return false // أدنى ظهور لم يتحقق بعد
    }

    /** تنظيف المنتهي دوريًا؛ يعيد المعرفات المُخفية. */
    fun sweep(nowMs: Long): List<String> {
        val dead = visible.filter { nowMs >= it.value.hideAtTs }.keys.toList()
        for (d in dead) visible.remove(d)
        return dead
    }

    fun visibleIds(): List<String> = visible.keys.toList()

    fun clear() = visible.clear()
}
