package com.veio.companion.data

/**
 * تكبير معاينة الوسائط: مستويات محصورة (1x..4x)، نقر مزدوج
 * يبدّل بين 1x و2.5x، وحدود تحريك (pan) متناسبة مع التكبير.
 * مغلق — لا وصول لصور فعلية.
 */
class MediaZoomModel(
    private val maxZoom: Double = 4.0
) {
    init {
        require(maxZoom in 1.5..8.0) { "أقصى تكبير غير منطقي" }
    }

    var zoom: Double = 1.0
        private set

    /** نقر مزدوج: بين 1x و2.5x. */
    fun doubleTap(): Double {
        zoom = if (zoom > 1.0) 1.0 else 2.5
        return zoom
    }

    /** تحديث التكبير بعامل قرص (بحدود). */
    fun pinch(factor: Double): Double {
        require(factor > 0.0) { "عامل موجب" }
        zoom = (zoom * factor).coerceIn(1.0, maxZoom)
        return zoom
    }

    /** حدود التحريك الأفقي/الرأسي بالبكسل لحجم معروض. */
    fun panBounds(displayWidthPx: Int, displayHeightPx: Int): Pair<Double, Double> {
        require(displayWidthPx > 0 && displayHeightPx > 0) { "أبعاد موجبة" }
        if (zoom <= 1.0) return Pair(0.0, 0.0)
        val x = (displayWidthPx * (zoom - 1.0)) / 2.0
        val y = (displayHeightPx * (zoom - 1.0)) / 2.0
        return Pair(x, y)
    }

    /** تقييد إزاحة داخل الحدود. */
    fun clampPan(dx: Double, dy: Double, displayWidthPx: Int, displayHeightPx: Int): Pair<Double, Double> {
        val (bx, by) = panBounds(displayWidthPx, displayHeightPx)
        return Pair(dx.coerceIn(-bx, bx), dy.coerceIn(-by, by))
    }

    /** إعادة إلى 1x (إغلاق المعاينة مثلًا). */
    fun reset(): Double {
        zoom = 1.0
        return zoom
    }
}
