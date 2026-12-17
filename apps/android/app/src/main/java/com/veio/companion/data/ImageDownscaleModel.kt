package com.veio.companion.data

/**
 * تصغير الصور قبل الرفع: أبعاد هدف حسب الاستخدام (صورة محادثة
 * 1600، مصغرة 256، صورة رمزية 512) مع الحفاظ على نسبة الأبعاد
 * وعدم التكبير أبدًا. مغلق — لا وصول لصور فعلية.
 */
class ImageDownscaleModel {
    enum class Use(val targetPx: Int, val qualityHint: Int) {
        CHAT(1600, 82), THUMBNAIL(256, 70), AVATAR(512, 85)
    }

    /** الأبعاد الجديدة داخل مربع الهدف دون تكبير. */
    fun targetDimensions(w: Int, h: Int, use: Use): Pair<Int, Int> {
        require(w > 0 && h > 0) { "أبعاد موجبة" }
        val target = use.targetPx
        val scale = minOf(1.0, target.toDouble() / maxOf(w, h))
        val nw = Math.max(1, Math.round(w * scale).toInt())
        val nh = Math.max(1, Math.round(h * scale).toInt())
        return Pair(nw, nh)
    }

    /** هل يحتاج تصغير أصلًا؟ */
    fun needsDownscale(w: Int, h: Int, use: Use): Boolean {
        require(w > 0 && h > 0) { "أبعاد موجبة" }
        return maxOf(w, h) > use.targetPx
    }

    /** تقدير الحجم بعد الضغط (بايت) بنموذج بسيط: نسبة الجودة. */
    fun estimateBytes(originalBytes: Int, use: Use): Int {
        require(originalBytes > 0) { "حجم موجب" }
        val factor = use.qualityHint / 100.0
        return Math.max(1, Math.round(originalBytes * factor).toInt())
    }

    /** وصف عربي للعملية المخططة. */
    fun planText(w: Int, h: Int, use: Use): String {
        val (nw, nh) = targetDimensions(w, h, use)
        return if (needsDownscale(w, h, use))
            "تصغير من " + w + "×" + h + " إلى " + nw + "×" + nh
        else "بلا تصغير (" + w + "×" + h + ")"
    }
}
