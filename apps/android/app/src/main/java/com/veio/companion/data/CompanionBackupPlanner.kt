package com.veio.companion.data

/**
 * مخطط النسخ الاحتياطي للجهاز: يخطط ماذا يُحفظ محليًا (الإعدادات،
 * الجورنال، الطابور) بحد حجم إجمالي مغلق — بلا رفع أي شيء لأي سحابة.
 * التخطيط فقط: اختيار الملفات وترتيبها وحساب الحجم المتوقع.
 */
class CompanionBackupPlanner(
    private val maxTotalBytes: Long = 10L * 1024 * 1024 // 10MB محليًا
) {
    data class Item(
        val name: String,
        val sizeBytes: Long,
        val priority: Int,     // 1 = أهم
        val isEssential: Boolean
    )

    data class Plan(val included: List<Item>, val excluded: List<Item>, val totalBytes: Long)

    /** يخطط النسخة: الأساسية أولًا، ثم بالأولوية، بلا تجاوز السقف. */
    fun plan(items: List<Item>): Plan {
        val clean = items.filter { it.sizeBytes >= 0 && it.name.isNotBlank() }
        val essential = clean.filter { it.isEssential }.sortedBy { it.priority }
        val optional = clean.filter { !it.isEssential }.sortedBy { it.priority }

        val included = mutableListOf<Item>()
        var total = 0L
        val excluded = mutableListOf<Item>()

        for (i in essential) {
            if (total + i.sizeBytes > maxTotalBytes) {
                // الأساسية لا تُستبعد بحجم أكبر من السقف — تُرفض ككل مع سبب.
                excluded.add(i)
                continue
            }
            included.add(i); total += i.sizeBytes
        }
        for (i in optional) {
            if (total + i.sizeBytes > maxTotalBytes) { excluded.add(i); continue }
            included.add(i); total += i.sizeBytes
        }
        return Plan(included, excluded, total)
    }

    /** هل النسخة ممكنة أصلًا؟ (الأساسية كلها تدخل السقف) */
    fun feasible(items: List<Item>): Boolean =
        plan(items).excluded.none { it.isEssential }

    /** وصف نصي عربي للخطة. */
    fun describe(p: Plan): String {
        val inc = p.included.size
        val exc = p.excluded.size
        val mb = p.totalBytes / (1024L * 1024)
        return "نسخة محلية: " + inc + " عناصر (" + mb + " ميجابايت)" +
            if (exc > 0) " — استُبعد " + exc + " لضيق السقف" else ""
    }
}
