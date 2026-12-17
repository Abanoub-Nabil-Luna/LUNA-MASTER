package com.veio.companion.data

/**
 * لوحة إحصاءات الرفيق: تجميعات يومية محصورة (رسائل، مرفقات،
 * أخطاء) مع مشتقات للعرض. أرقام فقط — لا يرسل شيئًا للخارج.
 */
class CompanionStatsDashboard {
    data class Day(val date: String, val messages: Int = 0, val attachments: Int = 0, val errors: Int = 0) {
        fun plusMessages(n: Int) = copy(messages = messages + n)
        fun plusAttachments(n: Int) = copy(attachments = attachments + n)
        fun plusErrors(n: Int) = copy(errors = errors + n)
    }

    private val days = LinkedHashMap<String, Day>()

    fun recordMessage(date: String, n: Int = 1) {
        require(n >= 0) { "عدد سالب" }
        days[date] = dayFor(date).plusMessages(n)
    }

    fun recordAttachment(date: String, n: Int = 1) {
        require(n >= 0) { "عدد سالب" }
        days[date] = dayFor(date).plusAttachments(n)
    }

    fun recordError(date: String, n: Int = 1) {
        require(n >= 0) { "عدد سالب" }
        days[date] = dayFor(date).plusErrors(n)
    }

    private fun dayFor(date: String): Day = days.getOrPut(date) { Day(date) }

    fun day(date: String): Day? = days[date]

    /** سلسلة آخر N أيام بترتيب الإدراج. */
    fun lastDays(n: Int): List<Day> = days.values.toList().takeLast(n.coerceAtLeast(0))

    fun totals(): Triple<Int, Int, Int> {
        var m = 0; var a = 0; var e = 0
        for (d in days.values) { m += d.messages; a += d.attachments; e += d.errors }
        return Triple(m, a, e)
    }

    /** أفضل يوم بالرسائل (لا شيء إن كان السجل فارغًا). */
    fun bestDay(): Day? = days.values.maxByOrNull { it.messages }

    fun errorRatePercent(): Int {
        val (m, _, e) = totals()
        if (m + e == 0) return 0
        return (e * 100) / (m + e)
    }
}
