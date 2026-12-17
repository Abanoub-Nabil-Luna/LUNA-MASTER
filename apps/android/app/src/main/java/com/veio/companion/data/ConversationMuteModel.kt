package com.veio.companion.data

/**
 * كتم المحادثات: مدد محصورة (ساعة/8 ساعات/دائم) لكل محادثة،
 * وقرار «هل مكتوم الآن» بالوقت الممرر من الخارج. مغلق —
 * بلا مؤقتات حقيقية ولا إشعارات فعلية هنا.
 */
class ConversationMuteModel {
    enum class Duration { ONE_HOUR, EIGHT_HOURS, FOREVER }

    private data class Mute(val untilMillis: Long) // Long.MAX_VALUE = دائم

    private val muted = HashMap<String, Mute>()

    /** كتم محادثة لمدة معينة انطلاقًا من الآن الممرر. */
    fun mute(conversationId: String, duration: Duration, nowMillis: Long): Long {
        require(conversationId.isNotBlank()) { "معرف المحادثة مطلوب" }
        require(nowMillis >= 0) { "زمن سالب" }
        val until = when (duration) {
            Duration.ONE_HOUR -> nowMillis + 3_600_000L
            Duration.EIGHT_HOURS -> nowMillis + 28_800_000L
            Duration.FOREVER -> Long.MAX_VALUE
        }
        muted[conversationId] = Mute(until)
        return until
    }

    /** هل المحادثة مكتومة في اللحظة الممررة؟ */
    fun isMuted(conversationId: String, nowMillis: Long): Boolean {
        val m = muted[conversationId] ?: return false
        if (nowMillis >= m.untilMillis) {
            muted.remove(conversationId)
            return false
        }
        return true
    }

    /** إلغاء الكتم صراحة. */
    fun unmute(conversationId: String): Boolean =
        muted.remove(conversationId) != null

    /** المدة المتبقية بالدقائق (دائمًا -1 للدائم). */
    fun remainingMinutes(conversationId: String, nowMillis: Long): Long {
        if (!isMuted(conversationId, nowMillis)) return 0
        val until = muted[conversationId]!!.untilMillis
        if (until == Long.MAX_VALUE) return -1
        return (until - nowMillis) / 60_000L
    }

    /** عدد المكتومة فعليًا الآن. */
    fun mutedCount(nowMillis: Long): Int {
        val stale = muted.entries.filter { nowMillis >= it.value.untilMillis }.map { it.key }
        stale.forEach { muted.remove(it) }
        return muted.size
    }

    /** تفسير نصي للحالة في قائمة المحادثات. */
    fun label(conversationId: String, nowMillis: Long): String {
        if (!isMuted(conversationId, nowMillis)) return "غير مكتومة"
        return if (remainingMinutes(conversationId, nowMillis) == -1L) "مكتومة دائمًا" else "مكتومة مؤقتًا"
    }
}
