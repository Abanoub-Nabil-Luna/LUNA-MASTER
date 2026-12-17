package com.veio.companion.data

/**
 * انتهاء صلاحية الرسائل (رسائل تختفي): مدد محصورة، قرار
 * «هل انتهت الآن؟» بالوقت الممرر، وعدّاد متبقٍ للعرض. مغلق —
 * الحذف الفعلي في طبقة التخزين.
 */
class MessageExpiryModel {
    enum class Preset(val seconds: Long?) {
        OFF(null), ONE_HOUR(3_600L), ONE_DAY(86_400L), ONE_WEEK(604_800L)
    }

    private val expiries = HashMap<String, Long>() // messageId → ينتهي عند

    /** تفعيل مدة على رسالة انطلاقًا من الآن الممرر. */
    fun arm(messageId: String, preset: Preset, nowMillis: Long): Long? {
        require(messageId.isNotBlank()) { "معرف الرسالة مطلوب" }
        require(nowMillis >= 0) { "زمن سالب" }
        val secs = preset.seconds ?: return null
        val at = nowMillis + secs * 1_000L
        expiries[messageId] = at
        return at
    }

    /** هل انتهت الرسالة الآن؟ (ينظف السجل عند الانتهاء) */
    fun expired(messageId: String, nowMillis: Long): Boolean {
        val at = expiries[messageId] ?: return false
        if (nowMillis >= at) {
            expiries.remove(messageId)
            return true
        }
        return false
    }

    /** الثواني المتبقية للعرض؛ null إن لم تُسجَّل. */
    fun secondsLeft(messageId: String, nowMillis: Long): Long? {
        val at = expiries[messageId] ?: return null
        return ((at - nowMillis).coerceAtLeast(0)) / 1_000L
    }

    /** نص العدّاد: «يبقى 4:59» أو فارغ. */
    fun countdownText(messageId: String, nowMillis: Long): String {
        val s = secondsLeft(messageId, nowMillis) ?: return ""
        val m = s / 60
        val r = s % 60
        return "يبقى " + m + ":" + String.format("%02d", r.toInt())
    }

    /** إلغاء انتهاء الصلاحية (حفظ يدوي). */
    fun disarm(messageId: String): Boolean =
        expiries.remove(messageId) != null

    fun armedCount(): Int = expiries.size
}
