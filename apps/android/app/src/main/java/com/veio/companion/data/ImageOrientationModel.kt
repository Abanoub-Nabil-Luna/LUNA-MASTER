package com.veio.companion.data

/**
 * اتجاه صورة (نموذج): قيم EXIF شائعة، تصحيح أبعاد عرض
 * بحسب الدوران، ونقليل الدوران إلى 0/90/180/270.
 */
class ImageOrientationModel {
    data class Display(val width: Int, val height: Int, val rotation: Int)

    /** تطبيع زاوية إلى {0, 90, 180, 270}. */
    fun normalize(deg: Int): Int {
        val r = ((deg % 360) + 360) % 360
        return (r / 90) * 90
    }

    /** أبعاد العرض بعد الدوران (تبادل عند 90/270). */
    fun displaySize(w: Int, h: Int, rotationDeg: Int): Display? {
        if (w <= 0 || h <= 0) return null
        val rot = normalize(rotationDeg)
        val swapped = rot == 90 || rot == 270
        return Display(
            width = if (swapped) h else w,
            height = if (swapped) w else h,
            rotation = rot
        )
    }

    /** هل الصورة عمودية بعد التصحيح؟ */
    fun isPortrait(w: Int, h: Int, rotationDeg: Int): Boolean {
        val d = displaySize(w, h, rotationDeg) ?: return false
        return d.height > d.width
    }

    /** نسبة العرض إلى الارتفاع مضروبة 100 (حتمية). */
    fun aspect100(w: Int, h: Int, rotationDeg: Int): Int? {
        val d = displaySize(w, h, rotationDeg) ?: return null
        return (d.width * 100) / d.height
    }
}
