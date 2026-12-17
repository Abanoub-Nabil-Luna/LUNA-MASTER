package com.veio.companion.data

/**
 * مخطط تنظيف الوسائط المحلية: يرشح عناصر الحذف من ذاكرة العرض
 * (مصغرات، مسودات فاشلة) بقرارات مغلقة — عمر، حجم، حالة إرسال.
 * لا يحذف أصلًا هنا: يخطط فقط (التنفيذ في طبقة Android).
 */
class MediaCleanupPlanner(
    private val keepDays: Int = 30,
    private val maxLocalCacheBytes: Long = 100L * 1024 * 1024 // 100MB
) {
    init { require(keepDays in 1..365) { "أيام الاحتفاظ 1..365" } }

    data class Item(
        val name: String,
        val sizeBytes: Long,
        val ageMs: Long,
        val uploaded: Boolean,      // هل أُرسل بنجاح؟
        val isEssential: Boolean    // مسودة غير مرسلة = أساسية
    )

    data class Decision(val delete: Boolean, val reason: String)

    /** قرار عنصر واحد. */
    fun decide(i: Item, nowMs: Long): Decision = when {
        i.isEssential -> Decision(false, "أساسي — مسودة غير مرسلة أو مفضلة")
        i.ageMs < keepDays * 24L * 60 * 60 * 1000 -> Decision(false, "داخل فترة الاحتفاظ")
        i.uploaded -> Decision(true, "مرفوع وأقدم من " + keepDays + " يوم")
        else -> Decision(true, "فاشل قديم غير مطلوب")
    }

    /**
     * خطة تنظيف حتى السقف: الأقدم المرفوع أولًا. لا يمس الأساسي أبدًا.
     * يعيد قائمة الحذف والأسباب وحجم المحرر المتوقع.
     */
    data class CleanupPlan(val toDelete: List<Item>, val freedBytes: Long, val keptEssential: Int)

    fun planOverage(items: List<Item>, nowMs: Long): CleanupPlan {
        val total = items.sumOf { it.sizeBytes }
        if (total <= maxLocalCacheBytes) {
            return CleanupPlan(emptyList(), 0, items.count { it.isEssential })
        }
        var over = total - maxLocalCacheBytes
        val candidates = items
            .filter { !it.isEssential }
            .sortedByDescending { it.ageMs } // الأقدم أولًا
        val toDelete = mutableListOf<Item>()
        var freed = 0L
        for (c in candidates) {
            if (over <= 0) break
            toDelete.add(c); freed += c.sizeBytes; over -= c.sizeBytes
        }
        return CleanupPlan(toDelete, freed, items.count { it.isEssential })
    }

    /** ملخص عربي. */
    fun describe(plan: CleanupPlan): String =
        if (plan.toDelete.isEmpty()) "لا تنظيف مطلوب"
        else "سيحرر " + (plan.freedBytes / (1024L * 1024)) + " ميجابايت بحذف " +
            plan.toDelete.size + " عنصرًا (الأساسي محفوظ: " + plan.keptEssential + ")"
}
