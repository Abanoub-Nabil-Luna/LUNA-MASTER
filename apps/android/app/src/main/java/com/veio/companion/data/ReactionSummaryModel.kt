package com.veio.companion.data

/**
 * تجميع التفاعلات على رسالة: عدّاد لكل إيموجي، أفضل ثلاثة
 * للعرض المختصر، وهل تفاعل المستخدم الحالي بينها. مغلق.
 */
class ReactionSummaryModel(
    private val allowed: Set<String> = DEFAULT_REACTIONS
) {
    init {
        require(allowed.isNotEmpty()) { "مجموعة تفاعلات فارغة" }
    }

    private val counts = LinkedHashMap<String, Int>()
    private var mine: String? = null

    /** تفاعل جديد من مستخدم آخر (إيموجي غير مسموح يُرفض). */
    fun onReaction(emoji: String, fromCurrentUser: Boolean): Boolean {
        if (!allowed.contains(emoji)) return false
        counts[emoji] = (counts[emoji] ?: 0) + 1
        if (fromCurrentUser) mine = emoji
        return true
    }

    /** سحب تفاعل المستخدم الحالي. */
    fun onUnreact(): Boolean {
        val m = mine ?: return false
        val left = (counts[m] ?: 0) - 1
        if (left <= 0) counts.remove(m) else counts[m] = left
        mine = null
        return true
    }

    /** أفضل ثلاثة للعرض: (إيموجي، عدد) بالأعلى أولًا. */
    fun topThree(): List<Pair<String, Int>> =
        counts.entries.sortedByDescending { it.value }.take(3).map { Pair(it.key, it.value) }

    /** النص المختصر: «👍 3 ❤️ 2 😂 1» أو نص فارغ. */
    fun badgeText(): String =
        topThree().joinToString(" ") { it.first + " " + it.second }

    /** إجمالي التفاعلات على الرسالة. */
    fun total(): Int = counts.values.sum()

    /** تفاعل المستخدم الحالي الحالي (لتحديد الحالة). */
    fun myReaction(): String? = mine

    companion object {
        val DEFAULT_REACTIONS: Set<String> = setOf("👍", "❤️", "😂", "😮", "😢", "🙏")
    }
}
