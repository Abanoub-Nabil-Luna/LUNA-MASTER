package com.veio.companion.data

/**
 * نموذج ثقة الجهاز: يقيّم مستوى ثقة العميل في الخادم المقترن بحسب
 * عوامل مغلقة (عمر الاقتران، نجاح التوقيعات المتتالية، تغيّر عنوان).
 * القرار يعرض للمستخدم ولا يمنع الاتصال وحده — ينبه فقط.
 */
class DeviceTrustModel(
    private val stalePairDays: Int = 90,
    private val maxConsecutiveFailures: Int = 3
) {
    enum class Level { TRUSTED, NOTICE, WARN }

    data class Inputs(
        val pairedAtMs: Long,
        val consecutiveSignatureFailures: Int,
        val serverAddressChanged: Boolean,
        val nowMs: Long
    )

    data class Verdict(val level: Level, val reasons: List<String>)

    fun evaluate(i: Inputs): Verdict {
        val reasons = mutableListOf<String>()
        var level = Level.TRUSTED

        val staleMs = stalePairDays * 24L * 60 * 60 * 1000
        if (i.nowMs - i.pairedAtMs > staleMs) {
            reasons.add("الاقتران قديم (أكثر من " + stalePairDays + " يومًا) — أعد الإقران لتجديد الثقة")
            if (level == Level.TRUSTED) level = Level.NOTICE
        }

        if (i.consecutiveSignatureFailures >= maxConsecutiveFailures) {
            reasons.add("فشل التوقيع " + i.consecutiveSignatureFailures + " مرات متتالية — تحقق من هوية الخادم")
            level = Level.WARN
        }

        if (i.serverAddressChanged) {
            reasons.add("تغير عنوان الخادم عن آخر اتصال — أكّد أن هذا هو خادمك")
            if (level == Level.TRUSTED) level = Level.NOTICE
        }

        return Verdict(level, reasons)
    }

    /** هل يعرض التحذير كمربع حوار (وليس سطرًا خفيفًا)؟ */
    fun needsDialog(v: Verdict): Boolean = v.level == Level.WARN

    /** سطر حالة للعرض. */
    fun line(v: Verdict): String = when (v.level) {
        Level.TRUSTED -> "الثقة سليمة"
        Level.NOTICE -> "ملاحظات: " + v.reasons.joinToString(" | ")
        Level.WARN -> "تحذير: " + v.reasons.joinToString(" | ")
    }
}
