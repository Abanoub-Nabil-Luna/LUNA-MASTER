package com.veio.companion.data

/**
 * ملحّد الإشعارات (digest): يجمع إشعارات المصدر المكتوم في ملخص واحد
 * بدل تكرار التنبيهات. القرار مغلق: عدد الأسطر، القص، الترتيب الزمني.
 */
class NotificationDigestComposer(
    private val maxItems: Int = 5,
    private val maxTitleChars: Int = 60,
    private val maxLineChars: Int = 120
) {
    init {
        require(maxItems in 1..20) { "maxItems يجب أن يكون بين 1 و20" }
        require(maxTitleChars > 0 && maxLineChars > 0) { "حدود القص يجب أن تكون موجبة" }
    }

    data class SourceNotification(
        val sourceId: String,
        val sourceLabel: String,
        val title: String,
        val body: String,
        val receivedAtMs: Long
    )

    data class Digest(
        val title: String,
        val bodyLines: List<String>,
        val included: Int,
        val omitted: Int
    )

    /**
     * يبني ملخصًا لمجموعة إشعارات مصدر واحد، الأحدث أولًا.
     * العناصر الزائدة تحسب "محذوفة" وتظهر في سطر الخلاصة.
     */
    fun compose(sourceLabel: String, items: List<SourceNotification>): Digest {
        if (items.isEmpty()) {
            return Digest(title = "", bodyLines = emptyList(), included = 0, omitted = 0)
        }
        val sorted = items.sortedByDescending { it.receivedAtMs }
        val chosen = sorted.take(maxItems)
        val omitted = sorted.size - chosen.size

        val lines = chosen.map { n ->
            val t = truncate(n.title.ifBlank { "إشعار" }, maxTitleChars)
            val b = truncate(n.body.replace('\n', ' ').trim(), maxLineChars)
            if (b.isBlank()) t else t + " — " + b
        }.toMutableList()

        if (omitted > 0) {
            lines.add("و" + omitted + " إشعارات أخرى مكتومة من " + sourceLabel)
        }

        val title = sourceLabel + ": " + items.size + " إشعار"
        return Digest(title = truncate(title, maxTitleChars), bodyLines = lines, included = chosen.size, omitted = omitted)
    }

    /** ملخص عبر مصادر متعددة: مصدر لكل مجموعة، الأكثر نشاطًا أولًا. */
    fun composeMulti(items: List<SourceNotification>): List<Digest> {
        return items.groupBy { it.sourceId }
            .map { (sourceId, group) ->
                compose(group.first().sourceLabel.ifBlank { sourceId }, group)
            }
            .filter { it.included > 0 }
            .sortedByDescending { it.included + it.omitted }
    }

    private fun truncate(text: String, max: Int): String {
        val t = text.trim()
        return if (t.length <= max) t else t.take(max - 1) + "…"
    }
}
