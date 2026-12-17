package com.veio.companion.data

/**
 * جدول كتم المحادثات: كتم مؤقت أو دائم لكل محادثة، مع
 * قرار "أبلغ أم لا" مغلق. الكتم الموقوف ينتهي بزمن مسرّر.
 */
class MuteScheduleModel {
    enum class Kind { NONE, UNTIL, FOREVER }

    data class Mute(val kind: Kind, val untilMs: Long = 0)

    private val mutes = HashMap<String, Mute>()

    fun muteUntil(id: String, untilMs: Long): Boolean {
        if (id.isBlank() || untilMs <= 0) return false
        mutes[id] = Mute(Kind.UNTIL, untilMs)
        return true
    }

    fun muteForever(id: String): Boolean {
        if (id.isBlank()) return false
        mutes[id] = Mute(Kind.FOREVER)
        return true
    }

    fun unmute(id: String): Boolean = mutes.remove(id) != null

    /** هل الرسائل مكتومة الآن؟ الكتم المؤقت ينتهي تلقائيًا. */
    fun isMuted(id: String, nowMs: Long): Boolean {
        val m = mutes[id] ?: return false
        return when (m.kind) {
            Kind.FOREVER -> true
            Kind.UNTIL -> nowMs < m.untilMs
            Kind.NONE -> false
        }
    }

    /** تنظيف الكتم المنتهي؛ يعيد عدد المحذوف. */
    fun sweepExpired(nowMs: Long): Int {
        val expired = mutes.filter { it.value.kind == Kind.UNTIL && it.value.untilMs <= nowMs }
        expired.keys.forEach { mutes.remove(it) }
        return expired.size
    }

    fun size(): Int = mutes.size
}
