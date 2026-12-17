package com.veio.companion.data

/**
 * تصدير محادثة إلى نص منسق: رأس بيانات وصفية، رسائل بترتيب
 * زمني، وفواصل. حد أقصى للرسائل وحجم، كل شيء محلي.
 */
class ChatExportModel {
    data class Msg(val id: String, val sender: String, val text: String, val ts: Long)

    private val exportLimit = 500
    private val maxChars = 200_000

    fun header(title: String, count: Int): String {
        val safeTitle = if (title.isBlank()) "محادثة" else title.trim()
        return "تصدير: " + safeTitle + " | عدد الرسائل: " + count
    }

    fun export(messages: List<Msg>, title: String): String? {
        if (messages.isEmpty()) return null
        val taken = messages.sortedBy { it.ts }.takeLast(exportLimit)
        val sb = StringBuilder()
        sb.append(header(title, taken.size)).append('\n')
        var prevDay = -1L
        for (m in taken) {
            val day = m.ts / 86_400_000L
            if (day != prevDay) {
                sb.append("--- يوم ").append(day).append(" ---\n")
                prevDay = day
            }
            val flattened = m.text.replace(Regex("[\\r\\n]+"), " ").replace(Regex("\\s{2,}"), " ").trim()
            val sanitized = flattened.replace(
                Regex("(?<!\\d)\\+?\\d[\\d\\s-]{6,}\\d(?!\\d)"),
                "[بيانات محجوبة]"
            )
            sb.append('[').append(m.sender).append("] ").append(sanitized).append('\n')
            if (sb.length > maxChars) return null // تجاوز الحد
        }
        return sb.toString()
    }

    fun charCount(text: String): Int = text.length

    /** Timestamp label used by local export previews (UTC-relative day counter). */
    fun stamp(timestampMs: Long): String {
        val safe = timestampMs.coerceAtLeast(0L)
        val day = safe / 86_400_000L
        val minutes = (safe % 86_400_000L) / 60_000L
        val hourText = (minutes / 60).toString().padStart(2, '0')
        val minuteText = (minutes % 60).toString().padStart(2, '0')
        return "ي" + day + " " + hourText + ":" + minuteText
    }

    /** أسماء الملفات المقترحة للتصدير، بأمان لأسماء الملفات. */
    fun suggestedFileName(title: String, ts: Long): String {
        val safe = title.trim().replace(Regex("[^\\p{L}\\p{N}_-]"), "_").take(40)
        val base = if (safe.isBlank()) "chat" else safe
        return base + "_" + ts + ".txt"
    }
}
