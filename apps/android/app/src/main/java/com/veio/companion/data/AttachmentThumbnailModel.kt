package com.veio.companion.data

/**
 * مصغرات صور المرفقات (نموذج): اختزال أبعاد للحافة القصوى،
 * تناسب العرض/الارتفاع، وحساب حجم بايت تقديري للنسخة المصغرة.
 * لا يفك شيفرة صور فعلية — حسابات أبعاد فقط.
 */
class AttachmentThumbnailModel {
    data class Dim(val width: Int, val height: Int)

    private val maxEdge = 256

    /** أبعاد مصغرة تحافظ النسبة والحافة القصوى 256. */
    fun thumbSize(w: Int, h: Int): Dim? {
        if (w <= 0 || h <= 0) return null
        val scale = maxEdge.toDouble() / maxOf(w, h)
        if (scale >= 1.0) return Dim(w, h) // أصغر أصلًا
        val tw = (w * scale).toInt().coerceAtLeast(1)
        val th = (h * scale).toInt().coerceAtLeast(1)
        return Dim(tw, th)
    }

    /** هل يحتاج تصغيرًا أصلًا؟ */
    fun needsShrink(w: Int, h: Int): Boolean =
        w > maxEdge || h > maxEdge

    /** حجم تقديري بالبايت: بكسلات × بايت/بكسل مضغوطًا. */
    fun estimateBytes(w: Int, h: Int, bytesPerPixel: Double = 0.25): Long? {
        if (w <= 0 || h <= 0 || bytesPerPixel <= 0) return null
        val d = thumbSize(w, h) ?: return null
        return (d.width.toLong() * d.height * 100L / 100L * (bytesPerPixel * 100).toLong()) / 100L
    }

    /** زاوية دوران مسموحة للعرض (تصحيح EXIF مبسط). */
    fun normalizeRotation(deg: Int): Int {
        val r = deg % 360
        return if (r < 0) r + 360 else r
    }
}
