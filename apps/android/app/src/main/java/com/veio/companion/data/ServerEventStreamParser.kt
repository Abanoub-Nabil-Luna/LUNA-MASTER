package com.veio.companion.data

/**
 * محلل تدفق أحداث الخادم: يستقبل أسطر JSON-NL خام (كما تصدرها وحدات
 * الخادم) ويفصل: سطر سليم/فاسد/فارغ، مع ترشيح حسب النوع والحد.
 * التحليل متسامح (بلا رمي) — سطر فاسد يعد ولا يوقف الدفعة.
 */
class ServerEventStreamParser {

    enum class LineKind { EVENT, CORRUPT, EMPTY }

    data class Line(
        val kind: LineKind,
        val type: String,
        val tsMs: Long,
        val payloadRaw: String
    )

    data class Batch(val events: List<Line>, val corruptCount: Int, val emptyCount: Int)

    /** يعالج دفعة أسطر خام ويعيد التصنيف. */
    fun parse(lines: List<String>): Batch {
        val events = mutableListOf<Line>()
        var corrupt = 0
        var empty = 0
        for (raw in lines) {
            val line = raw.trim()
            if (line.isEmpty()) { empty++; continue }
            if (!line.startsWith("{") || !line.endsWith("}")) { corrupt++; continue }
            val type = extractString(line, "type")
            val ts = extractLong(line, "ts")
            if (type == null || ts == null) { corrupt++; continue }
            events.add(Line(LineKind.EVENT, type, ts, line))
        }
        return Batch(events, corrupt, empty)
    }

    /** يرشح الأحداث لنوع معين مع حد. */
    fun filterType(batch: Batch, type: String, limit: Int = 100): List<Line> =
        batch.events.filter { it.type == type }.take(maxOf(1, limit))

    /** الأحدث أولًا بزمن. */
    fun newestFirst(batch: Batch): List<Line> = batch.events.sortedByDescending { it.tsMs }

    /** هل الدفعة سليمة بنيويًا؟ (فاسد أقل من 10% وبها أحداث) */
    fun isHealthy(batch: Batch): Boolean {
        val total = batch.events.size + batch.corruptCount
        if (total == 0) return false
        return batch.corruptCount * 10 < total && batch.events.isNotEmpty()
    }

    /** استخراج قيمة نصية بمفتاح من سطر JSON مبسط (بلا محلل كامل). */
    fun extractString(line: String, key: String): String? {
        val needle = "\"" + key + "\""
        val idx = line.indexOf(needle)
        if (idx < 0) return null
        var i = idx + needle.length
        while (i < line.length && line[i] != ':') i++
        i++
        while (i < line.length && line[i] == ' ') i++
        if (i >= line.length || line[i] != '"') return null
        val sb = StringBuilder()
        i++
        while (i < line.length) {
            val ch = line[i]
            if (ch == '\\' && i + 1 < line.length) { sb.append(line[i + 1]); i += 2; continue }
            if (ch == '"') return sb.toString()
            sb.append(ch)
            i++
        }
        return null
    }

    /** استخراج عدد صحيح بمفتاح. */
    fun extractLong(line: String, key: String): Long? {
        val needle = "\"" + key + "\""
        val idx = line.indexOf(needle)
        if (idx < 0) return null
        var i = idx + needle.length
        while (i < line.length && line[i] != ':') i++
        i++
        val sb = StringBuilder()
        while (i < line.length && (line[i].isDigit() || (i == idx && line[i] == '-'))) {
            if (line[i].isDigit() || line[i] == '-') sb.append(line[i])
            i++
        }
        return sb.toString().toLongOrNull()
    }
}
