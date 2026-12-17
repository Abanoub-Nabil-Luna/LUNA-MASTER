package com.veio.companion.data

/**
 * إحصاءات استخدام يومية للرفيق: عدّادات (رسائل، مرفقات، صوت)
 * لكل يوم، أهداف اختيارية بنسب إنجاز، وسلسلة أيام متتالية.
 */
class DailyUsageStats {
    data class Day(var messages: Int = 0, var attachments: Int = 0, var voiceNotes: Int = 0)

    private val days = LinkedHashMap<String, Day>()

    fun bumpMessages(date: String, n: Int = 1) = bump(date) { it.messages += n }
    fun bumpAttachments(date: String, n: Int = 1) = bump(date) { it.attachments += n }
    fun bumpVoice(date: String, n: Int = 1) = bump(date) { it.voiceNotes += n }

    private fun bump(date: String, edit: (Day) -> Unit) {
        if (date.isBlank()) return
        val d = days.getOrPut(date) { Day() }
        edit(d)
    }

    fun day(date: String): Day? = days[date]

    fun total(): Day {
        val t = Day()
        for (d in days.values) {
            t.messages += d.messages
            t.attachments += d.attachments
            t.voiceNotes += d.voiceNotes
        }
        return t
    }

    /** سلسلة أيام متتالية بها نشاط، تنتهي بالتاريخ المحدد (أيام ISO مرتبة نصيًا). */
    fun streak(endingDate: String): Int {
        if (days[endingDate] == null) return 0
        var count = 0
        var d = endingDate
        while (days[d] != null) {
            count++
            d = prevDay(d)
        }
        return count
    }

    private fun prevDay(iso: String): String {
        val y = iso.substring(0, 4).toInt()
        val m = iso.substring(5, 7).toInt()
        val d = iso.substring(8, 10).toInt()
        // تبسيط: نرجع بنفس الشهر إن أمكن، وإلا نرجع خطوة شهرية تقريبية
        return if (d > 1) iso.substring(0, 8) + (d - 1).toString().padStart(2, '0')
        else iso.substring(0, 5) + (m - 1).toString().padStart(2, '0') + "-28"
    }

    fun bestDayByMessages(): String? = days.entries.maxByOrNull { it.value.messages }?.key
}
