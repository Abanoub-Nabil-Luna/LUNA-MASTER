package com.veio.companion.data

/**
 * تجاوز ساعات السكون لكل محادثة: المحادثة العادية تخضع
 * للنافذة العامة، والتجاوز يسمح مؤقتًا حتى موعد انتهاء.
 * مغلق — الوقت والنافذة العامة تُمرران من الخارج.
 */
class QuietOverrideModel(
    private val maxOverrideHours: Long = 8
) {
    init {
        require(maxOverrideHours in 1..72) { "حد التجاوز معقول" }
    }

    private val overrides = HashMap<String, Long>() // محادثة → حتى

    /** تفعيل تجاوز لمدة ساعات (بحد النموذج). */
    fun grant(conversationId: String, hours: Long, nowMillis: Long): Long? {
        require(conversationId.isNotBlank()) { "معرف المحادثة مطلوب" }
        require(hours > 0) { "ساعات موجبة" }
        require(nowMillis >= 0) { "زمن سالب" }
        if (hours > maxOverrideHours) return null
        val until = nowMillis + hours * 3_600_000L
        overrides[conversationId] = until
        return until
    }

    /** القرار النهائي: داخل السكون العام؟ ومتجاوز؟ */
    fun shouldNotify(conversationId: String, inGlobalQuietHours: Boolean, nowMillis: Long): Boolean {
        if (!inGlobalQuietHours) return true
        val until = overrides[conversationId] ?: return false
        if (nowMillis >= until) {
            overrides.remove(conversationId)
            return false
        }
        return true
    }

    /** إلغاء تجاوز يدويًا. */
    fun revoke(conversationId: String): Boolean =
        overrides.remove(conversationId) != null

    /** نص حالة التجاوز في إعدادات المحادثة. */
    fun statusText(conversationId: String, nowMillis: Long): String {
        val until = overrides[conversationId]
        if (until == null || nowMillis >= until) return "خاضعة للسكون العام"
        val hours = (until - nowMillis) / 3_600_000L
        return "متجاوزة لمدة " + hours + " ساعة"
    }

    fun activeCount(nowMillis: Long): Int =
        overrides.count { it.value > nowMillis }
}
