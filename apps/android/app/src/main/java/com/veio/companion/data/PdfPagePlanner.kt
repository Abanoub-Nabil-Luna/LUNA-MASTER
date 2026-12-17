package com.veio.companion.data

/**
 * مخطط صفحات PDF للمعاينة: يوزع الصفحات على عرض شاشة الرفيق
 * وحد صفحات المعاينة المجانية، بلا فتح الملف.
 */
class PdfPagePlanner(
    private val freePageLimit: Int = 10,
    private val pageAspect: Double = 1.414 // A4 تقريبًا
) {
    data class Plan(val totalPages: Int, val previewablePages: Int, val pageWidthPx: Int, val pageHeightPx: Int, val needsUpgrade: Boolean)

    fun plan(totalPages: Int, screenW: Int): Plan {
        require(totalPages >= 0) { "عدد صفحات سالب" }
        require(screenW > 0) { "عرض شاشة غير صالح" }
        val w = screenW.coerceAtMost(600)
        val h = (w * pageAspect).toInt()
        val previewable = minOf(totalPages, freePageLimit)
        return Plan(
            totalPages = totalPages,
            previewablePages = previewable,
            pageWidthPx = w,
            pageHeightPx = h,
            needsUpgrade = totalPages > freePageLimit
        )
    }

    /** فهرس الصفحات القابلة للعرض (1-based). */
    fun visiblePageIndexes(plan: Plan): List<Int> =
        (1..plan.previewablePages).toList()

    fun remainingPages(plan: Plan): Int = (plan.totalPages - plan.previewablePages).coerceAtLeast(0)
}
