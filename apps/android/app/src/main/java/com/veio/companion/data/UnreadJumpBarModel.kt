package com.veio.companion.data

/**
 * شريط «انتقل إلى غير المقروء»: يظهر عند وجود رسائل غير مقروءة
 * فوق الشاشة، بعدد تقديري وخطوات قفز مقربة. مغلق.
 */
class UnreadJumpBarModel(
    private val jumpStep: Int = 20
) {
    init {
        require(jumpStep in 5..100) { "خطوة القفز معقولة" }
    }

    private var unreadAbove: Int = 0

    /** تحديث عدد غير المقروء فوق الموضع الحالي. */
    fun setUnreadAbove(count: Int) {
        require(count >= 0) { "عدد غير سالب" }
        unreadAbove = count
    }

    /** ظهور الشريط؟ (على الأقل واحدة) */
    fun visible(): Boolean = unreadAbove > 0

    /** نص الشريط: «↑ 12 رسالة غير مقروءة». */
    fun text(): String? =
        if (!visible()) null else "↑ " + unreadAbove.toString() + " غير مقروءة"

    /** عدد خطوات القفز المطلوبة للوصول. */
    fun jumpStepsNeeded(): Int =
        if (!visible()) 0 else ((unreadAbove + jumpStep - 1) / jumpStep)

    /** القفز خطوة: يخصم من العدّاد ويعيد الموضع الجديد (فهرس نسبي). */
    fun jumpOnce(currentIndex: Int): Int {
        require(currentIndex >= 0) { "موضع غير سالب" }
        val step = minOf(jumpStep, unreadAbove)
        unreadAbove -= step
        return currentIndex - step
    }

    /** استهلاك كامل (وصل للقاع من غير مقروء). */
    fun markAllReadLocally(): Boolean {
        unreadAbove = 0
        return true
    }
}
