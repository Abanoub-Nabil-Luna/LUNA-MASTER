package com.veio.companion.data

/**
 * موضع التمرير في سجل الرسائل: التصاق بالأسفل عند الفتح، وعرض
 * شارة «رسائل جديدة» إذا وصلت رسالة والمستخدم ليس عند القاع.
 * مغلق: المواضع والأطوال تُمرر من الخارج.
 */
class ScrollPositionModel(
    private val stickThresholdPx: Int = 80
) {
    init {
        require(stickThresholdPx >= 0) { "عتبة سالبة" }
    }

    private var pendingNewBelow = 0

    /** هل يجب تثبيت العرض على القاع؟ (المستخدم قريب من القاع) */
    fun shouldStickToBottom(distanceFromBottomPx: Int): Boolean =
        distanceFromBottomPx <= stickThresholdPx

    /** وصول رسالة جديدة: يلتصق تلقائيًا إن كان عند القاع، وإلا يعدّ الشارة. */
    fun onIncomingMessage(distanceFromBottomPx: Int): Boolean {
        return if (shouldStickToBottom(distanceFromBottomPx)) {
            pendingNewBelow = 0
            true
        } else {
            pendingNewBelow++
            false
        }
    }

    /** نص شارة «رسائل جديدة» إن وُجدت. */
    fun newBelowBadgeText(): String? =
        if (pendingNewBelow > 0) "رسائل جديدة: " + pendingNewBelow else null

    /** المستخدم نقر الشارة أو نزل للقاع: تصفير. */
    fun onJumpedToBottom(): Boolean {
        pendingNewBelow = 0
        return true
    }

    /** موضع الاستعادة المحفوظ لقائمة (استعادة موضع عند العودة). */
    fun saveAnchor(index: Int, offsetPx: Int): Pair<Int, Int> {
        require(index >= 0 && offsetPx >= 0) { "قيم سالبة" }
        return Pair(index, offsetPx)
    }
}
