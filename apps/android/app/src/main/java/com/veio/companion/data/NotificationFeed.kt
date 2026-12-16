package com.veio.companion.data

/**
 * نموذج إشعارات الرفيق المحلية (نظام #21) — حقول عرض فقط بلا أي تنفيذ شبكة.
 * المسار /v1/notifications مقفول افتراضيًا على الخادم: نطاق "notifications:read"
 * يمنحه المالك للجهاز صراحة، والمعالج مسجل على الكمبيوتر وإلا فشل 503.
 */
data class NotificationItem(
    val id: String,
    val title: String,
    val body: String,
    val createdAt: String,
    val read: Boolean
)

/** حزمة إشعارات محللة من نص JSON عبر المحلل النقي (قابلة للاختبار على JVM). */
data class NotificationFeed(val items: List<NotificationItem>)

object NotificationFeedParser {
    /** نفس سقف الخادم للاستجابة الواحدة. */
    const val MAX_ITEMS = 100

    /**
     * يحلل شكل {"items":[...]} كما يعيده الخادم. يتسامح مع الحقول الناقصة
     * (قيم افتراضية آمنة) والعناصر غير الكائنية (تُتخطى)، ويقص العدد عند
     * MAX_ITEMS، ويرفض JSON التالف بخطأ عربي من محلل JsonParser.
     */
    fun parse(jsonText: String): NotificationFeed {
        val root = JsonParser.parse(jsonText)
        val obj = root as? JsonValue.JsonObject
            ?: throw JsonParseException("شكل الرد غير متوقع: كائن JSON مطلوب.", 0)
        val rawItems = obj.optArray("items")
        val items = ArrayList<NotificationItem>(minOf(rawItems.size, MAX_ITEMS))
        for (entry in rawItems) {
            if (items.size >= MAX_ITEMS) {
                break
            }
            val itemObj = entry as? JsonValue.JsonObject ?: continue
            items.add(
                NotificationItem(
                    id = itemObj.optString("id"),
                    title = itemObj.optString("title"),
                    body = itemObj.optString("body"),
                    createdAt = itemObj.optString("created_at"),
                    read = itemObj.optBool("read", false)
                )
            )
        }
        return NotificationFeed(items)
    }
}
