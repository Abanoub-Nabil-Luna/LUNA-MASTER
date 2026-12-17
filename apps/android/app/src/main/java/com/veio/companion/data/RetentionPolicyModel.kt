package com.veio.companion.data

/**
 * سياسة احتفاظ بالنسخ: سقف عددي وسقف عمر، وقرار ما يُحذف
 * (الأقدم أولًا) مع حماية نسخ معلّمة «مهمة». بلا حذف صامت —
 * تعيد قائمة المحذوف.
 */
class RetentionPolicyModel(
    private val maxCopies: Int = 7,
    private val maxAgeDays: Int = 30
) {
    data class Copy(val id: String, val atMs: Long, val important: Boolean = false)

    init {
        require(maxCopies > 0 && maxAgeDays > 0) { "سياسة غير صالحة" }
    }

    private val dayMs = 24L * 60 * 60 * 1000

    /** قرارات حذف: يحمي المهم، ثم العمر، ثم السقف العددي. */
    fun prune(copies: List<Copy>, nowMs: Long): List<String> {
        val delete = mutableListOf<String>()
        val keep = mutableListOf<Copy>()
        // العمر أولًا (المهم يعفى من العمر لكن ليس من السقف)
        for (c in copies) {
            if (!c.important && nowMs - c.atMs > maxAgeDays * dayMs) delete.add(c.id)
            else keep.add(c)
        }
        // السقف العددي على الباقي: الأقدم يُحذف أولًا (حتى المهم إن لزم)
        val sorted = keep.sortedBy { it.atMs }
        var excess = sorted.size - maxCopies
        if (excess > 0) {
            for (c in sorted) {
                if (excess == 0) break
                if (!delete.contains(c.id)) { delete.add(c.id); excess-- }
            }
        }
        return delete
    }

    fun survivors(copies: List<Copy>, nowMs: Long): List<Copy> {
        val del = prune(copies, nowMs).toSet()
        return copies.filter { it.id !in del }
    }
}
