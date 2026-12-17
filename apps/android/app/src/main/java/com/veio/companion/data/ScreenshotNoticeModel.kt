package com.veio.companion.data

/**
 * تنبيه لقطات الشاشة داخل المحادثة: عند حدث لقطة يعرف الحاجب
 * هل يُعرض إشعار داخل التطبيق، مع تقييد التكرار (مرة كل فترة
 * لكل محادثة) واحترام وضع الخصوصية الذي يمنعه كليًا. مغلق —
 * الحدث يُمرر من النظام، ولا وصول لوسائط هنا.
 */
class ScreenshotNoticeModel(
    private val dedupWindowMillis: Long = 60_000
) {
    init {
        require(dedupWindowMillis > 0) { "نافذة التقييد موجبة" }
    }

    private var privacyMode: Boolean = false
    private val lastNoticeAt = HashMap<String, Long>()

    fun setPrivacyMode(on: Boolean) { privacyMode = on }

    fun isPrivacyMode(): Boolean = privacyMode

    /**
     * حدث لقطة شاشة في محادثة: يقرر عرض التنبيه الداخلي.
     * يعيد true إن عُرض الآن، وfalse إن كُتم (تكرار/خصوصية).
     */
    fun onScreenshotEvent(conversationId: String, nowMillis: Long): Boolean {
        require(conversationId.isNotBlank()) { "معرف المحادثة مطلوب" }
        require(nowMillis >= 0) { "زمن سالب" }
        if (privacyMode) return false
        val last = lastNoticeAt[conversationId]
        if (last != null && nowMillis - last < dedupWindowMillis) return false
        lastNoticeAt[conversationId] = nowMillis
        return true
    }

    /** نص التنبيه داخل التطبيق (لا يخرج من الجهاز أبدًا). */
    fun noticeText(): String = "أُلتقطت لقطة شاشة لهذه المحادثة"

    /** إعادة ضبط تقييد المحادثة (عند فتحها من جديد). */
    fun reset(conversationId: String): Boolean =
        lastNoticeAt.remove(conversationId) != null

    /** عدد المحادثات ذات تنبيه حديث ضمن النافذة. */
    fun activeCount(nowMillis: Long): Int =
        lastNoticeAt.count { nowMillis - it.value < dedupWindowMillis }
}
