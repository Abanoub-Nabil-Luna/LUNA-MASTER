package com.veio.companion.data

/**
 * مُصدِّر سجل تشخيصي: صفوف بطابع زمني ومستوى، مرشح
 * بالمستوى، حد أقصى للصفوف، وصياغة نصية آمنة بلا أسرار.
 */
class LogExporter {
    enum class Level { DEBUG, INFO, WARN, ERROR }

    data class Entry(val ts: Long, val level: Level, val tag: String, val message: String)

    private val entries = ArrayDeque<Entry>()
    private val maxEntries = 500

    @Synchronized
    fun log(ts: Long, level: Level, tag: String, message: String): Boolean {
        if (tag.isBlank()) return false
        if (entries.size >= maxEntries) entries.removeFirst()
        entries.addLast(Entry(ts, level, tag.trim(), message.take(300)))
        return true
    }

    /** صفوف بمستوى معين فأعلى (ترتيب ERROR > WARN > INFO > DEBUG). */
    @Synchronized
    fun since(level: Level): List<Entry> {
        val order = Level.values()
        val min = order.indexOf(level)
        return entries.filter { order.indexOf(it.level) >= min }
    }

    /** صياغة نصية: [ts][LEVEL] tag: message */
    fun render(filter: Level = Level.DEBUG): String =
        since(filter).joinToString("\n") {
            "[" + it.ts + "][" + it.level.name + "] " + it.tag + ": " + it.message
        }

    /** تنظيف أي جزء يبدو سرًا (بادئة known prefixes). */
    fun scrub(text: String): String {
        var out = text
        for (secret in listOf("token=", "password=", "api_key=")) {
            val i = out.indexOf(secret)
            if (i >= 0) {
                val end = out.indexOf(' ', i)
                val upto = if (end < 0) out.length else end
                out = out.substring(0, i) + secret + "[REDACTED]" + out.substring(upto)
            }
        }
        return out
    }

    @Synchronized
    fun size(): Int = entries.size

    @Synchronized
    fun clear() = entries.clear()
}
