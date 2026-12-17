package com.veio.companion.data

/**
 * مرشح منتقي الوسائط: تصفية عناصر المعرض محليًا حسب النوع
 * والحجم الأقصى المطابق لسياسة الرفع، مع ترتيب الأحدث أولًا
 * وسقف عرض. مغلق — لا وصول فعلي للمعرض.
 */
class MediaPickerFilterModel(
    private val maxImageBytes: Long = 10L * 1024 * 1024,
    private val maxVideoBytes: Long = 50L * 1024 * 1024,
    private val displayCap: Int = 60
) {
    init {
        require(maxImageBytes > 0 && maxVideoBytes >= maxImageBytes) { "سقوف غير منطقية" }
        require(displayCap in 10..500) { "سقف عرض معقول" }
    }

    data class Item(val id: String, val mime: String, val sizeBytes: Long, val takenAt: Long)

    /** هل العنصر مقبول للرفع؟ (نوع معروف وحجم ضمن سقفه) */
    fun acceptable(item: Item): Boolean {
        val m = item.mime.lowercase()
        return when {
            m.startsWith("image/") -> item.sizeBytes in 1..maxImageBytes
            m.startsWith("video/") -> item.sizeBytes in 1..maxVideoBytes
            else -> false
        }
    }

    /** قائمة العرض: المقبول فقط، الأحدث أولًا، بسقف. */
    fun filter(items: List<Item>): List<Item> =
        items.filter { acceptable(it) }
            .sortedByDescending { it.takenAt }
            .take(displayCap)

    /** عدد المستبعد وسببه (لعرض تلميح). */
    fun exclusionReason(item: Item): String? {
        val m = item.mime.lowercase()
        return when {
            m.startsWith("image/") && item.sizeBytes > maxImageBytes -> "صورة أكبر من الحد"
            m.startsWith("video/") && item.sizeBytes > maxVideoBytes -> "فيديو أكبر من الحد"
            !m.startsWith("image/") && !m.startsWith("video/") -> "نوع غير مدعوم"
            item.sizeBytes <= 0L -> "ملف فارغ"
            else -> null
        }
    }
}
