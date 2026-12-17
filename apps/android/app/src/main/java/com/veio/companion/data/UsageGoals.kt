package com.veio.companion.data

/**
 * أهداف استخدام لطف (اختيارية): هدف يومي للرسائل/المرفقات،
 * نسبة إنجاز، وعدم توبيخ — نصوص محايدة فقط.
 */
class UsageGoals(
    private val dailyMessages: Int = 50,
    private val dailyAttachments: Int = 10
) {
    init {
        require(dailyMessages > 0 && dailyAttachments > 0) { "أهداف غير صالحة" }
    }

    fun messagePercent(done: Int): Int = percent(done, dailyMessages)

    fun attachmentPercent(done: Int): Int = percent(done, dailyAttachments)

    private fun percent(done: Int, goal: Int): Int {
        require(done >= 0) { "منجز سالب" }
        return ((done * 100) / goal).coerceAtMost(100)
    }

    /** نص حالة محايد بلا لوم. */
    fun messageText(done: Int): String = when {
        done >= dailyMessages -> "أنجزت هدف اليوم — أحسنت"
        done == 0 -> "لم تبدأ بعد — لا ضغط"
        else -> "تقدم لطيف: " + messagePercent(done) + "٪ من الهدف"
    }

    fun isGoalMet(done: Int, goal: Int): Boolean = done >= goal
}
