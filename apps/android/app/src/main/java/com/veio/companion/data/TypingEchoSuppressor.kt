package com.veio.companion.data

/**
 * كابتة صدى الكتابة: عندما يظهر "يكتب الآن" من الطرف الآخر مرتين
 * (الخادم + قناة مباشرة) يعرضها مرة واحدة بنافذة زمنية لكل محادثة.
 */
class TypingEchoSuppressor(
    private val windowMs: Long = 8_000,
    private val maxTracked: Int = 32
) {
    private val lastShown = HashMap<String, Long>()

    /** يعيد true إن كان يجب عرض المؤشر الآن (أول مرة بالنافذة). */
    fun shouldShow(conversationId: String, nowMs: Long): Boolean {
        val last = lastShown[conversationId]
        if (last != null && nowMs - last < windowMs) return false
        if (last == null && lastShown.size >= maxTracked) {
            val oldest = lastShown.entries.minByOrNull { it.value }
            if (oldest != null) lastShown.remove(oldest.key)
        }
        lastShown[conversationId] = nowMs
        return true
    }

    /** إخفاء المؤشر عند توقف الكتابة (يزيد سماحية العرض لاحقًا). */
    fun onStop(conversationId: String) {
        lastShown.remove(conversationId)
    }

    fun trackedCount(): Int = lastShown.size
}
