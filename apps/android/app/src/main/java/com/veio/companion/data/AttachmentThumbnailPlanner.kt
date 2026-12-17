package com.veio.companion.data

/**
 * مخطط المصغرات: يحسب أبعاد مصغرة محفوظة النسبة لعرضها في المعرض
 * بلا فك/تحويل فعلي هنا (JVM خالص — الحساب فقط).
 */
class AttachmentThumbnailPlanner {

    enum class ThumbSize { SMALL, MEDIUM, LARGE }

    data class Plan(
        val widthPx: Int,
        val heightPx: Int,
        val targetMaxSidePx: Int,
        val needsScale: Boolean
    )

    fun targetPx(size: ThumbSize): Int = when (size) {
        ThumbSize.SMALL -> 120
        ThumbSize.MEDIUM -> 320
        ThumbSize.LARGE -> 640
    }

    /**
     * خطة مصغرة: يحفظ النسبة ويلائم داخل المربع المستهدف.
     * الأبعاد الصفرية أو السالبة ترفض بسباب عربي.
     */
    fun plan(width: Int, height: Int, size: ThumbSize): Plan {
        require(width > 0 && height > 0) { "أبعاد المصدر يجب أن تكون موجبة" }
        val target = targetPx(size)
        val maxSide = maxOf(width, height)
        if (maxSide <= target) {
            return Plan(width, height, target, needsScale = false)
        }
        val ratio = target.toDouble() / maxSide
        val w = Math.max(1, Math.round(width * ratio).toInt())
        val h = Math.max(1, Math.round(height * ratio).toInt())
        return Plan(w, h, target, needsScale = true)
    }

    /** قرار: هل المصغر يكفي للشبكة؟ (عرض لا يقل عن نصف المستهدف) */
    fun sufficientForGrid(p: Plan): Boolean = p.widthPx >= p.targetMaxSidePx / 2

    /** حجم ذاكرة تقديري بالبايت للاستيعاب في المعرض (ARGB). */
    fun estimatedBytes(p: Plan): Long = p.widthPx.toLong() * p.heightPx * 4L

    /** ملخص عربي للعرض عند اختيار مصغر. */
    fun describe(p: Plan): String =
        if (p.needsScale) "مصغر " + p.targetMaxSidePx + "px (مقصوص من " + p.widthPx + "×" + p.heightPx + ")"
        else "الحجم الأصلي يكفي"
}
