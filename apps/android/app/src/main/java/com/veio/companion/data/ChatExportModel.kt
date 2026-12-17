package com.veio.companion.data

/**
 * تصدير محادثة من الجهاز: يبني نصًا قابلًا للمشاركة (بإذن المالك فقط)
 * بصيغة موحدة، مع تنقية الخصوصية قبل التجميع، وحدود مغلقة.
 * التنفيذ الفعلي للمشاركة في طبقة Android — هنا البناء والتنقية.
 */
class ChatExportModel(
    private val redactor: CompanionPrivacyRedactor = CompanionPrivacyRedactor(),
    private val maxMessages: Int = 500
) {
    data class Message(val text: String, val atMs: Long, val fromMe: Boolean)

    data class Export(val header: String, val lines: List<String>, val redactionsApplied: Int)

    fun build(title: String, messages: List<Message>): Export {
        val sorted = messages.sortedBy { it.atMs }.takeLast(maxMessages)
        var redactions = 0
        val lines = mutableListOf<String>()
        for (m in sorted) {
            val r = redactor.redact(m.text)
            redactions += r.hits
            val who = if (m.fromMe) "أنا" else "الطرف الآخر"
            val t = r.redacted.replace('\n', ' ').trim()
            lines.add(who + " (" + stamp(m.atMs) + "): " + t)
        }
        return Export(
            header = "تصدير محادثة: " + title.take(40) + " — " + sorted.size + " رسالة",
            lines = lines,
            redactionsApplied = redactions
        )
    }

    /** نص كامل جاهز للحفظ. */
    fun asText(e: Export): String = e.header + "\n" + e.lines.joinToString("\n")

    /** طابع زمني بصيغة موحدة (وقت محلي تقريبي بالمللي منذ الإيقاع). */
    fun stamp(atMs: Long): String {
        val sec = atMs / 1000
        val days = sec / 86400
        val rem = sec % 86400
        val h = rem / 3600
        val m = (rem % 3600) / 60
        return "ي" + days + " " + String.format("%02d:%02d", h, m)
    }
}
