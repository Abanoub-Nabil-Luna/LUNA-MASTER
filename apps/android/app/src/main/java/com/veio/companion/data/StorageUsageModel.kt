package com.veio.companion.data

/**
 * نموذج استخدام التخزين المحلي: يجمع أحجام الفئات (صور، صوت، ملفات،
 * كاش مصغرات) ويعرضها بعربية مع نسب، وقرار "اقترب من الحد".
 */
class StorageUsageModel(
    private val warnAtPercent: Int = 80,
    private val quotaBytes: Long = 500L * 1024 * 1024 // 500MB سقف منطقي
) {
    init {
        require(warnAtPercent in 1..100) { "عتبة التحذير 1..100" }
    }

    data class Usage(
        val imagesBytes: Long = 0,
        val voiceBytes: Long = 0,
        val filesBytes: Long = 0,
        val thumbsCacheBytes: Long = 0
    ) {
        fun total(): Long = imagesBytes + voiceBytes + filesBytes + thumbsCacheBytes
    }

    data class CategoryView(val label: String, val bytes: Long, val percent: Int)

    /** عرض الفئات بترتيب تنازلي حسب الحجم، نسب محسوبة على الإجمالي. */
    fun categories(u: Usage): List<CategoryView> {
        val total = u.total()
        if (total == 0L) return emptyList()
        fun pct(b: Long) = ((b * 100) / total).toInt()
        return listOf(
            CategoryView("الصور", u.imagesBytes, pct(u.imagesBytes)),
            CategoryView("الرسائل الصوتية", u.voiceBytes, pct(u.voiceBytes)),
            CategoryView("الملفات", u.filesBytes, pct(u.filesBytes)),
            CategoryView("كاش المصغرات", u.thumbsCacheBytes, pct(u.thumbsCacheBytes))
        ).sortedByDescending { it.bytes }
    }

    /** قرار: هل نحذر المستخدم الآن؟ */
    fun shouldWarn(u: Usage): Boolean = u.total() * 100 >= quotaBytes * warnAtPercent

    /** سطر حالة عربي. */
    fun statusLine(u: Usage): String {
        val mb = u.total() / (1024L * 1024)
        val q = quotaBytes / (1024L * 1024)
        return "التخزين المحلي: " + mb + "/" + q + " ميجابايت" +
            if (shouldWarn(u)) " — اقترب من الحد" else ""
    }

    /** أكبر فئة — هدف التنظيف المقترح. */
    fun biggestCategory(u: Usage): CategoryView? = categories(u).firstOrNull()
}
