package com.veio.companion.data

/**
 * استمرارية طابور الرفع (نظام #21).
 *
 * حالة UploadQueue يجب أن تنجو من إغلاق التطبيق: يُسلسَل الطابور إلى
 * JSON نصي (بلا مكتبات خارجية) ويُقرأ متسامحًا عند الإقلاع — ملف فاسد أو
 * مقطوع يعني "ابدأ فارغًا" ولا إطلاقًا منكسرًا. المخطط مُرقّم
 * (schemaVersion) حتى تكون الترقيات مستقبلية بأمان.
 *
 * الخصوصية: لا مسارات ملفات ولا رموز داخل الحالة — معرفات ومسارات منطقية
 * فقط (kind/status/index) وحجم بالبايتات.
 */
class UploadQueuePersistence(
    private val config: Config = Config()
) {
    data class Config(
        val schemaVersion: Int = 1,
        /** حد أقصى لحجم نص الحالة المقبول للقراءة (حماية من ملف مسمم). */
        val maxTextBytes: Int = 256 * 1024,
        /** أقصى عدد بنود يُقرأ من الحالة. */
        val maxItems: Int = 200
    ) {
        init {
            require(maxTextBytes > 0 && maxItems > 0) { "حدود موجبة" }
        }
    }

    /** بند طابور قابل للتسلسل (مرآة منطقية لبند UploadQueue). */
    data class QueuedItem(
        val kind: String,
        val status: String,
        val attempt: Int,
        val sizeBytes: Long,
        val logicalName: String
    )

    @Synchronized
    fun serialize(items: List<QueuedItem>): String {
        val parts = items.map { item ->
            json(
                listOf(
                    "kind" to quote(item.kind),
                    "status" to quote(item.status),
                    "attempt" to item.attempt.toString(),
                    "sizeBytes" to item.sizeBytes.toString(),
                    "logicalName" to quote(item.logicalName)
                )
            )
        }
        return json(
            listOf(
                "schemaVersion" to config.schemaVersion.toString(),
                "items" to ("[" + parts.joinToString(",") + "]")
            )
        )
    }

    /** قراءة متسامحة: أي خلل → قائمة فارغة (لا استثناءات للملف التالف). */
    @Synchronized
    fun deserialize(text: String): List<QueuedItem> {
        if (text.length > config.maxTextBytes) return emptyList()
        val itemsJson = extractArray(text, "items") ?: return emptyList()
        val version = extractNumber(text, "schemaVersion") ?: return emptyList()
        if (version != config.schemaVersion.toLong()) return emptyList()
        val result = ArrayList<QueuedItem>()
        var index = 0
        while (index < itemsJson.length && result.size < config.maxItems) {
            val obj = nextObject(itemsJson, index) ?: break
            // بند فاسد يُتخطى ولا يُسقط بقية البنود السليمة.
            val parsed = parseItem(obj.first)
            if (parsed != null) result.add(parsed)
            index = obj.second + 1
        }
        return result
    }

    // ---------- الداخلية: تحليل يدوي محدود (أجسام مسطحة فقط) ----------

    private fun parseItem(obj: String): QueuedItem? {
        val kind = extractString(obj, "kind") ?: return null
        val status = extractString(obj, "status") ?: return null
        val attempt = extractNumber(obj, "attempt") ?: return null
        val sizeBytes = extractNumber(obj, "sizeBytes") ?: return null
        val logicalName = extractString(obj, "logicalName") ?: return null
        if (attempt < 0 || attempt > Int.MAX_VALUE.toLong() || sizeBytes < 0) return null
        return QueuedItem(kind, status, attempt.toInt(), sizeBytes, logicalName)
    }

    private fun extractArray(text: String, key: String): String? {
        val keyIdx = text.indexOf("\"" + key + "\"")
        if (keyIdx < 0) return null
        val colon = text.indexOf(':', keyIdx + key.length + 2)
        if (colon < 0) return null
        val open = text.indexOf('[', colon)
        if (open < 0) return null
        var depth = 0
        var inString = false
        var escaped = false
        for (i in open until text.length) {
            val ch = text[i]
            if (inString) {
                if (escaped) escaped = false
                else if (ch == '\\') escaped = true
                else if (ch == '"') inString = false
                continue
            }
            when (ch) {
                '"' -> inString = true
                '[' -> depth++
                ']' -> {
                    depth--
                    if (depth == 0) return text.substring(open, i + 1)
                }
            }
        }
        return null
    }

    private fun nextObject(text: String, from: Int): Pair<String, Int>? {
        val open = text.indexOf('{', from)
        if (open < 0) return null
        var depth = 0
        var inString = false
        var escaped = false
        for (i in open until text.length) {
            val ch = text[i]
            if (inString) {
                if (escaped) escaped = false
                else if (ch == '\\') escaped = true
                else if (ch == '"') inString = false
                continue
            }
            when (ch) {
                '"' -> inString = true
                '{' -> depth++
                '}' -> {
                    depth--
                    if (depth == 0) return text.substring(open, i + 1) to i
                }
            }
        }
        return null
    }

    private fun extractString(obj: String, key: String): String? {
        val keyIdx = obj.indexOf("\"" + key + "\"")
        if (keyIdx < 0) return null
        val colon = obj.indexOf(':', keyIdx + key.length + 2)
        if (colon < 0) return null
        val openQuote = obj.indexOf('"', colon)
        if (openQuote < 0) return null
        val sb = StringBuilder()
        var i = openQuote + 1
        while (i < obj.length) {
            val ch = obj[i]
            if (ch == '\\' && i + 1 < obj.length) {
                val next = obj[i + 1]
                when (next) {
                    '"' -> sb.append('"')
                    '\\' -> sb.append('\\')
                    'n' -> sb.append('\n')
                    't' -> sb.append('\t')
                    'r' -> sb.append('\r')
                    else -> return null
                }
                i += 2
                continue
            }
            if (ch == '"') return sb.toString()
            sb.append(ch)
            i++
        }
        return null
    }

    private fun extractNumber(text: String, key: String): Long? {
        val keyIdx = text.indexOf("\"" + key + "\"")
        if (keyIdx < 0) return null
        val colon = text.indexOf(':', keyIdx + key.length + 2)
        if (colon < 0) return null
        val sb = StringBuilder()
        for (i in colon + 1 until text.length) {
            val ch = text[i]
            if (ch.isDigit() || (sb.isEmpty() && ch == '-')) sb.append(ch)
            else if (sb.isNotEmpty()) break
            else if (ch != ' ') break
        }
        if (sb.isEmpty()) return null
        return sb.toString().toLongOrNull()
    }

    // ---------- مُسلسل JSON مشترك (نفس منطق UploadPayloadBuilder) ----------

    private fun json(pairs: List<Pair<String, String>>): String =
        "{" + pairs.joinToString(",") { (k, v) -> quote(k) + ":" + v } + "}"

    private fun quote(text: String): String {
        val sb = StringBuilder(text.length + 2)
        sb.append('"')
        for (ch in text) {
            when (ch) {
                '"' -> { sb.append('\\'); sb.append('"') }
                '\\' -> { sb.append('\\'); sb.append('\\') }
                '\n' -> { sb.append('\\'); sb.append('n') }
                '\r' -> { sb.append('\\'); sb.append('r') }
                '\t' -> { sb.append('\\'); sb.append('t') }
                else -> if (ch < ' ') {
                    sb.append('\\').append('u')
                        .append(String.format("%04x", ch.code))
                } else {
                    sb.append(ch)
                }
            }
        }
        sb.append('"')
        return sb.toString()
    }
}
