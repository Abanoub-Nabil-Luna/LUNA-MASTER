package com.veio.companion.data

/**
 * محلل الإشارات @: يستخرج أسماء المستخدمين المشار إليهم من نص
 * رسالة مع مواضعها، بقواعد اسم صارمة (حروف/أرقام/شرطة سفلية،
 * 3-24 حرفًا) وسقف عدد. مغلق وقابل للاختبار.
 */
class MentionParserModel(
    private val maxMentions: Int = 10
) {
    init {
        require(maxMentions in 1..50) { "سقف الإشارات غير منطقي" }
    }

    private fun isValidChar(c: Char): Boolean =
        c.isLetterOrDigit() || c == '_'

    /** هل الاسم المرشح صالح؟ (طول + أحرف مسموحة) */
    fun isValidName(name: String): Boolean {
        if (name.length < 3 || name.length > 24) return false
        return name.all { isValidChar(it) }
    }

    /** استخراج الإشارات: (الاسم، بداية، نهاية) بدون تكرار وبسقف. */
    fun parse(text: String): List<Triple<String, Int, Int>> {
        val out = ArrayList<Triple<String, Int, Int>>()
        val seen = HashSet<String>()
        var i = 0
        while (i < text.length && out.size < maxMentions) {
            if (text[i] == '@') {
                var j = i + 1
                while (j < text.length && isValidChar(text[j])) j++
                val name = text.substring(i + 1, j)
                if (isValidName(name) && seen.add(name)) {
                    out.add(Triple(name, i, j))
                }
                i = j
            } else {
                i++
            }
        }
        return out
    }

    /** أسماء فقط للعرض في شريحة «مشار إليهم». */
    fun names(text: String): List<String> = parse(text).map { it.first }

    /** هل يجب تفعيل اقتراحات @ أثناء الكتابة؟ (آخر رمز @ مفتوح) */
    fun shouldShowSuggestions(textUpToCursor: String): Boolean {
        val at = textUpToCursor.lastIndexOf('@')
        if (at < 0) return false
        val partial = textUpToCursor.substring(at + 1)
        return partial.length <= 24 && partial.all { isValidChar(it) }
    }
}
