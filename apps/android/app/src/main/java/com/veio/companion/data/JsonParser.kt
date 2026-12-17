package com.veio.companion.data

/**
 * محلل JSON نقي (JDK فقط) لأكواد الرفيق القابلة للاختبار على JVM — بلا
 * org.json ولا أي مكتبة خارجية. يدعم المواصفة القياسية: كائنات، مصفوفات،
 * سلاسل بهروبات كاملة (بما فيها الأزواج البديلة يونيكود)، أرقامًا صارمة،
 * وقيم true/false/null، ويرفض الصيغ الخارجة عن المواصفة بأخطاء عربية
 * توضح موضع الخلل.
 *
 * حدود أمان مقصودة:
 * - عمق تعشيش أقصى 64 لمقاومة انفجار المكدس على مدخلات عدوانية.
 * - لا يُقبل أي محتوى بعد نهاية القيمة الجذرية.
 * - المفتاح المكرر في كائن: الأخير يفوز (سلوك موثق).
 */
class JsonParseException(message: String, val offset: Int) : Exception(message)

sealed class JsonValue {
    object JsonNull : JsonValue()
    data class JsonBool(val value: Boolean) : JsonValue()
    data class JsonNumber(val raw: String) : JsonValue() {
        fun toDouble(): Double = raw.toDouble()
        fun toLong(fallback: Long = 0L): Long = raw.toLongOrNull() ?: fallback
    }
    data class JsonString(val value: String) : JsonValue()
    data class JsonArray(val items: List<JsonValue>) : JsonValue()
    data class JsonObject(val fields: Map<String, JsonValue>) : JsonValue() {
        operator fun get(name: String): JsonValue? = fields[name]

        fun optString(name: String, fallback: String = ""): String {
            val value = fields[name] ?: return fallback
            return (value as? JsonString)?.value ?: fallback
        }

        fun optBool(name: String, fallback: Boolean = false): Boolean {
            val value = fields[name] ?: return fallback
            return (value as? JsonBool)?.value ?: fallback
        }

        fun optArray(name: String): List<JsonValue> {
            val value = fields[name] ?: return emptyList()
            return (value as? JsonArray)?.items ?: emptyList()
        }
    }
}

object JsonParser {
    private const val MAX_DEPTH = 64

    fun parse(text: String): JsonValue {
        val scanner = Scanner(text)
        scanner.skipWhitespace()
        val value = parseValue(scanner, 0)
        scanner.skipWhitespace()
        if (!scanner.atEnd()) {
            throw JsonParseException("بيانات زائدة بعد نهاية JSON.", scanner.index)
        }
        return value
    }

    private class Scanner(val text: String) {
        var index = 0

        fun atEnd(): Boolean = index >= text.length

        fun peek(): Char {
            if (atEnd()) throw JsonParseException("انتهى النص قبل اكتمال القيمة.", index)
            return text[index]
        }

        fun next(): Char {
            val current = peek()
            index += 1
            return current
        }

        fun skipWhitespace() {
            while (!atEnd()) {
                val current = text[index]
                if (current == ' ' || current == '\t' || current == '\n' || current == '\r') {
                    index += 1
                } else {
                    break
                }
            }
        }

        fun expect(expected: Char) {
            val current = next()
            if (current != expected) {
                throw JsonParseException("توقعت '" + expected + "' ووجدت '" + current + "'.", index)
            }
        }
    }

    private fun parseValue(scanner: Scanner, depth: Int): JsonValue {
        if (depth > MAX_DEPTH) {
            throw JsonParseException("تعشيش JSON أعمق من المسموح (64).", scanner.index)
        }
        return when (scanner.peek()) {
            '{' -> parseObject(scanner, depth)
            '[' -> parseArray(scanner, depth)
            '"' -> JsonValue.JsonString(parseString(scanner))
            't' -> parseLiteral(scanner, "true", JsonValue.JsonBool(true))
            'f' -> parseLiteral(scanner, "false", JsonValue.JsonBool(false))
            'n' -> parseLiteral(scanner, "null", JsonValue.JsonNull)
            else -> parseNumber(scanner)
        }
    }

    private fun parseLiteral(scanner: Scanner, word: String, value: JsonValue): JsonValue {
        for (expected in word) {
            if (scanner.next() != expected) {
                throw JsonParseException("قيمة غير معروفة؛ توقعت " + word + ".", scanner.index)
            }
        }
        return value
    }

    private fun parseObject(scanner: Scanner, depth: Int): JsonValue {
        scanner.expect('{')
        val fields = LinkedHashMap<String, JsonValue>()
        scanner.skipWhitespace()
        if (scanner.peek() == '}') {
            scanner.next()
            return JsonValue.JsonObject(fields)
        }
        while (true) {
            scanner.skipWhitespace()
            if (scanner.peek() != '"') {
                throw JsonParseException("توقعت مفتاحًا نصيًا.", scanner.index)
            }
            val key = parseString(scanner)
            scanner.skipWhitespace()
            scanner.expect(':')
            scanner.skipWhitespace()
            fields[key] = parseValue(scanner, depth + 1)
            scanner.skipWhitespace()
            val separator = scanner.next()
            if (separator == '}') {
                return JsonValue.JsonObject(fields)
            }
            if (separator != ',') {
                throw JsonParseException("توقعت ',' أو '}' بعد القيمة.", scanner.index)
            }
        }
    }

    private fun parseArray(scanner: Scanner, depth: Int): JsonValue {
        scanner.expect('[')
        val items = ArrayList<JsonValue>()
        scanner.skipWhitespace()
        if (scanner.peek() == ']') {
            scanner.next()
            return JsonValue.JsonArray(items)
        }
        while (true) {
            scanner.skipWhitespace()
            items.add(parseValue(scanner, depth + 1))
            scanner.skipWhitespace()
            val separator = scanner.next()
            if (separator == ']') {
                return JsonValue.JsonArray(items)
            }
            if (separator != ',') {
                throw JsonParseException("توقعت ',' أو ']' بعد العنصر.", scanner.index)
            }
        }
    }

    private fun parseString(scanner: Scanner): String {
        scanner.expect('"')
        val out = StringBuilder()
        while (true) {
            if (scanner.atEnd()) {
                throw JsonParseException("سلسلة غير مغلقة.", scanner.index)
            }
            val current = scanner.next()
            if (current == '"') {
                return out.toString()
            }
            if (current == '\\') {
                parseEscape(scanner, out)
            } else if (current.code < 0x20) {
                throw JsonParseException("حرف تحكم خام داخل سلسلة JSON.", scanner.index)
            } else {
                out.append(current)
            }
        }
    }

    private fun parseEscape(scanner: Scanner, out: StringBuilder) {
        val escape = scanner.next()
        when (escape) {
            '"' -> out.append('"')
            '\\' -> out.append('\\')
            '/' -> out.append('/')
            'b' -> out.append(8.toChar())
            'f' -> out.append(12.toChar())
            'n' -> out.append('\n')
            'r' -> out.append('\r')
            't' -> out.append('\t')
            'u' -> out.append(parseUnicodeEscape(scanner))
            else -> throw JsonParseException("هروب غير معروف في السلسلة.", scanner.index)
        }
    }

    private fun parseUnicodeEscape(scanner: Scanner): String {
        val first = readHex4(scanner)
        if (first in 0xD800..0xDBFF) {
            if (scanner.next() != '\\' || scanner.next() != 'u') {
                throw JsonParseException("زوج بديل ناقص بعد بديل عالٍ.", scanner.index)
            }
            val second = readHex4(scanner)
            if (second !in 0xDC00..0xDFFF) {
                throw JsonParseException("البديل المنخفض غير صالح.", scanner.index)
            }
            val codePoint = 0x10000 + ((first - 0xD800) shl 10) + (second - 0xDC00)
            return String(Character.toChars(codePoint))
        }
        if (first in 0xDC00..0xDFFF) {
            throw JsonParseException("بديل منخفض بلا بديل عالٍ.", scanner.index)
        }
        return String(Character.toChars(first))
    }

    private fun readHex4(scanner: Scanner): Int {
        var value = 0
        repeat(4) {
            if (scanner.atEnd()) {
                throw JsonParseException("هروب يونيكود ناقص.", scanner.index)
            }
            val current = scanner.next()
            val digit = when (current) {
                in '0'..'9' -> current - '0'
                in 'a'..'f' -> current - 'a' + 10
                in 'A'..'F' -> current - 'A' + 10
                else -> throw JsonParseException("رقم سداسي غير صالح في هروب يونيكود.", scanner.index)
            }
            value = (value shl 4) or digit
        }
        return value
    }

    private fun parseNumber(scanner: Scanner): JsonValue {
        val start = scanner.index
        if (scanner.peek() == '-') {
            scanner.next()
        }
        if (scanner.atEnd()) {
            throw JsonParseException("رقم ناقص.", scanner.index)
        }
        val firstDigit = scanner.peek()
        if (firstDigit == '0') {
            scanner.next()
        } else if (firstDigit in '1'..'9') {
            while (!scanner.atEnd() && scanner.text[scanner.index] in '0'..'9') {
                scanner.index += 1
            }
        } else {
            throw JsonParseException("رقم JSON غير صالح.", scanner.index)
        }
        if (!scanner.atEnd() && scanner.text[scanner.index] == '.') {
            scanner.next()
            if (scanner.atEnd() || scanner.text[scanner.index] !in '0'..'9') {
                throw JsonParseException("كسر رقمي ناقص.", scanner.index)
            }
            while (!scanner.atEnd() && scanner.text[scanner.index] in '0'..'9') {
                scanner.index += 1
            }
        }
        if (!scanner.atEnd() && (scanner.text[scanner.index] == 'e' || scanner.text[scanner.index] == 'E')) {
            scanner.next()
            if (!scanner.atEnd() && (scanner.text[scanner.index] == '+' || scanner.text[scanner.index] == '-')) {
                scanner.next()
            }
            if (scanner.atEnd() || scanner.text[scanner.index] !in '0'..'9') {
                throw JsonParseException("أُس رقمي ناقص.", scanner.index)
            }
            while (!scanner.atEnd() && scanner.text[scanner.index] in '0'..'9') {
                scanner.index += 1
            }
        }
        return JsonValue.JsonNumber(scanner.text.substring(start, scanner.index))
    }
}
