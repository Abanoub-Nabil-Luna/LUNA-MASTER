package com.veio.companion.data

/**
 * إجراءات السحب على فقاعة/محادثة: سحب يمين → تفاعل سريع،
 * سحب يسار → أرشفة أو كتم حسب الإعداد، بعتبات نسبية وقرار
 * مغلق. لا لفتحات نظام هنا — قرار العرض فقط.
 */
class SwipeActionModel(
    private val triggerRatio: Double = 0.35
) {
    enum class Action { NONE, REACT, ARCHIVE, MUTE }

    init {
        require(triggerRatio in 0.1..0.9) { "عتبة السحب معقولة" }
    }

    private var leftAction: Action = Action.ARCHIVE

    /** تخصيص إجراء السحب لليسار (أرشفة أو كتم). */
    fun setLeftAction(a: Action): Boolean {
        if (a != Action.ARCHIVE && a != Action.MUTE) return false
        leftAction = a
        return true
    }

    fun leftAction(): Action = leftAction

    /** قرار السحب: (اتجاه، نسبة الإنجاز 0..1، الإجراء الناتج). */
    fun resolve(directionRight: Boolean, dragPx: Float, rowWidthPx: Float): Triple<Action, Double, String> {
        require(dragPx >= 0f && rowWidthPx > 0f) { "قياسات صالحة" }
        val ratio = (dragPx / rowWidthPx).toDouble()
        val clamped = ratio.coerceIn(0.0, 1.0)
        val action = if (ratio >= triggerRatio) {
            if (directionRight) Action.REACT else leftAction
        } else Action.NONE
        val hint = when (action) {
            Action.REACT -> "أفلت للتفاعل"
            Action.ARCHIVE -> "أفلت للأرشفة"
            Action.MUTE -> "أفلت للكتم"
            Action.NONE -> ""
        }
        return Triple(action, clamped, hint)
    }

    /** هل يجب اهتزاز تأكيد عند العتبة؟ */
    fun hapticAtThreshold(ratio: Double): Boolean =
        ratio >= triggerRatio

    /** تسمية عربية للإجراء. */
    fun label(a: Action): String = when (a) {
        Action.REACT -> "تفاعل"
        Action.ARCHIVE -> "أرشفة"
        Action.MUTE -> "كتم"
        Action.NONE -> "بدون"
    }
}
