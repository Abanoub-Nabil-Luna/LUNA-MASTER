package com.veio.companion.data

/**
 * نموذج معرض المرفقات المحلي (نظام #21).
 *
 * بعد رفع مرفقات، يعرض الرفيق "ماذا أرسلت للكمبيوتر": فهرس محلي من بيانات
 * استجابة الخادم (id/mime/size/name) مع فرز، وفلترة نوع، وترقيم صفحات
 * (صفحة ثابتة الحجم)، وحد صريح على حجم الفهرس في الذاكرة.
 *
 * الخصوصية: الأسماء المعروضة جاءت منقية من الخادم (sanitize_name في
 * loky_link_uploads.py) — لا مسارات ولا شيء حساس هنا.
 */
class MediaGalleryModel(
    private val pageCapacity: Int = 30,
    private val maxItems: Int = 600
) {
    init {
        require(pageCapacity in 5..100) { "حجم الصفحة بين 5 و 100" }
        require(maxItems >= pageCapacity && maxItems <= 5000) { "سقف العناصر معقول" }
    }

    data class GalleryItem(
        val id: String,
        val mime: String,
        val sizeBytes: Long,
        val displayName: String,
        val savedAtMs: Long
    )

    private val items = ArrayList<GalleryItem>()

    /** إدخال دفعة من استجابة الخادم: أي صف غير كامل يُتخطى بصمت. */
    @Synchronized
    fun ingest(rows: List<Map<String, *>>, atMs: Long): Int {
        var accepted = 0
        for (row in rows) {
            val id = (row["id"] as? String)?.trim() ?: continue
            if (id.length != 32 || !id.all { it in '0'..'9' || it in 'a'..'f' }) continue
            val mime = (row["mime"] as? String)?.trim()?.lowercase() ?: continue
            if (mime !in setOf("image/jpeg", "image/png", "image/webp", "application/pdf")) continue
            val size = (row["size"] as? Number)?.toLong() ?: continue
            if (size <= 0) continue
            val name = (row["name"] as? String)?.trim().orEmpty().ifEmpty { "مرفق" }
            items.add(GalleryItem(id, mime, size, name, atMs))
            accepted++
        }
        while (items.size > maxItems) items.removeAt(0)
        return accepted
    }

    /** صفحة مرتبة (الأحدث أولًا) بفلتر نوع اختياري. */
    @Synchronized
    fun page(page: Int, mime: String? = null): List<GalleryItem> {
        require(page >= 0) { "رقم الصفحة غير سالب" }
        val filtered = if (mime == null) items else items.filter { it.mime == mime }
        val sorted = filtered.sortedByDescending { it.savedAtMs }
        val from = page * pageCapacity
        if (from >= sorted.size) return emptyList()
        return sorted.subList(from, minOf(from + pageCapacity, sorted.size)).map { it.copy() }
    }

    @Synchronized
    fun count(mime: String? = null): Int =
        if (mime == null) items.size else items.count { it.mime == mime }

    @Synchronized
    fun totalBytes(): Long = items.sumOf { it.sizeBytes }

    @Synchronized
    fun clear() = items.clear()
}
