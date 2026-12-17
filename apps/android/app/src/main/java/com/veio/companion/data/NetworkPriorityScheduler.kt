package com.veio.companion.data

/**
 * أولوية استخدام الشبكة: أي عملية تُنفذ أولًا عند نافذة
 * ضيقة (مزامنة عاجلة > رسالة > مرفق > تحسينات)، مع تجويع
 * عادل للبند الأخير.
 */
class NetworkPriorityScheduler {
    enum class Op { URGENT_SYNC, MESSAGE, ATTACHMENT, OPTIMIZATION }

    private val weights = mapOf(
        Op.URGENT_SYNC to 4,
        Op.MESSAGE to 3,
        Op.ATTACHMENT to 2,
        Op.OPTIMIZATION to 1
    )

    private val used = mutableMapOf(Op.URGENT_SYNC to 0, Op.MESSAGE to 0, Op.ATTACHMENT to 0, Op.OPTIMIZATION to 0)

    /** ترتيب مقترح للنافذة الحالية: الأقل استخدامًا ضمن الأثقل وزنًا أولًا. */
    fun suggestOrder(): List<Op> =
        Op.values().sortedWith(compareByDescending<Op> { weights[it]!! }.thenBy { used[it]!! })

    fun record(op: Op) {
        used[op] = (used[op] ?: 0) + 1
    }

    fun usage(op: Op): Int = used[op] ?: 0

    /** هل التحسينات ممنوعة الآن (استخدام أعلى من الحد النسبي)؟ */
    fun optimizationsAllowed(totalOps: Int): Boolean = totalOps < 10 || (usage(Op.OPTIMIZATION) * 10) < totalOps

    fun reset() = used.keys.forEach { used[it] = 0 }
}
