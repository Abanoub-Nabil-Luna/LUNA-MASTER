package com.veio.companion.data

/**
 * شريط تفاعلات للعرض: يحول عدّادات إلى شرائح عرض محصورة
 * (أكثر 3 رموز)، ونص ملخص عربي، وقرار إظهار الشريط.
 */
class ReactionBarModel(private val maxVisible: Int = 3) {
    init {
        require(maxVisible in 1..5) { "حد عرض خارج النطاق" }
    }

    data class Chip(val emoji: String, val count: Int, val includesMe: Boolean)

    /** شرائح العرض من عدّادات كاملة + رمز تفاعلي الخاص بالمستخدم. */
    fun chips(counts: List<Pair<String, Int>>, myEmoji: String?): List<Chip> {
        val visible = counts.take(maxVisible)
        val out = visible.map { Chip(it.first, it.second, includesMe = it.first == myEmoji) }
        // إن كان تفاعلي خارج المعروض: أدرجه بدل الأخير
        if (myEmoji != null && out.none { it.emoji == myEmoji }) {
            val mineCount = counts.firstOrNull { it.first == myEmoji }?.second ?: 0
            if (mineCount > 0) {
                return out.dropLast(1) + Chip(myEmoji, mineCount, includesMe = true)
            }
        }
        return out
    }

    fun showBar(counts: List<Pair<String, Int>>): Boolean =
        counts.isNotEmpty() && counts.sumOf { it.second } > 0

    fun summary(chips: List<Chip>): String {
        if (chips.isEmpty()) return ""
        val total = chips.sumOf { it.count }
        return chips.joinToString(" ") { it.emoji + " " + it.count } + " (" + total + ")"
    }
}
