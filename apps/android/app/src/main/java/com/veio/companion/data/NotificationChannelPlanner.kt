package com.veio.companion.data

/**
 * مخطط قنوات الإشعارات Android: يخطط إنشاء قنوات ثابتة (IDs) وقرار
 * أي قناة يستخدم لأي إشعار. الأهمية → قناة، والقنوات مهمة لنظام
 * Android (لا تُحذف بعد الإنشاء — لذلك الخطة ثابتة الوصف).
 */
class NotificationChannelPlanner {

    data class Channel(
        val id: String,
        val label: String,
        val importance: Int,   // 0 منخفض..3 عالٍ
        val showsBadge: Boolean
    )

    fun plannedChannels(): List<Channel> = listOf(
        Channel("veio_uploads", "حالة رفع المرفقات", 2, true),
        Channel("veio_messages", "رسائل الخادم", 1, true),
        Channel("veio_alerts", "تنبيهات عالية الأولوية", 3, true),
        Channel("veio_digest", "الملخص المكتوم", 0, false),
        Channel("veio_system", "حالة النظام", 1, false)
    )

    fun byId(id: String): Channel? = plannedChannels().firstOrNull { it.id == id }

    /** قرار القناة لأهمية معينة (مطابق لموجّه الإشعارات). */
    fun channelForPriority(priority: Int): Channel = when {
        priority >= 2 -> byId("veio_alerts")!!
        priority == 1 -> byId("veio_messages")!!
        else -> byId("veio_digest")!!
    }

    /** قناة حالة الرفع. */
    fun uploadsChannel(): Channel = byId("veio_uploads")!!

    /** وصف عربي لأهمية (لشاشة الإعدادات). */
    fun importanceLabel(importance: Int): String = when {
        importance >= 3 -> "عالية — نافذة فورية مع صوت"
        importance == 2 -> "متوسطة عالية — نافذة فورية"
        importance == 1 -> "عادية — درج الإشعارات"
        else -> "منخفضة — بلا إزعاج"
    }

    /** عقد الثبات: IDs لا تتغير بين الإصدارات — اختبار يثبتها. */
    fun idsAreStableContract(): List<String> = plannedChannels().map { it.id }
}
