package com.veio.companion.data

/**
 * تصحيح نص التفريغ الصوتي: تعديل مقطع بالاستبدال مع حفظ
 * تاريخ التعديلات المحدود، وحساب ثقة التعديل (نسبة التغيير).
 * مغلق — التفريغ الفعلي في طبقة أخرى.
 */
class TranscriptFixModel(
    private val historyCap: Int = 5
) {
    init {
        require(historyCap >= 1) { "سقف التاريخ موجب" }
    }

    private val history = ArrayList<Pair<String, String>>() // (قبل، بعد)

    /** تطبيق تصحيح: استبدال أول ظهور لنص بخلافه. */
    fun apply(text: String, wrong: String, right: String): String {
        require(wrong.isNotBlank()) { "النص الخاطئ مطلوب" }
        val out = text.replaceFirst(wrong, right)
        if (out != text) {
            history.add(Pair(text, out))
            while (history.size > historyCap) history.removeAt(0)
        }
        return out
    }

    /** نسبة التغيير بين نسختين (0.0..1.0) بسيطًا بالأحرف. */
    fun changeRatio(before: String, after: String): Double {
        val maxLen = maxOf(before.length, after.length)
        if (maxLen == 0) return 0.0
        var diff = 0
        val minLen = minOf(before.length, after.length)
        for (i in 0 until minLen) if (before[i] != after[i]) diff++
        diff += Math.abs(before.length - after.length)
        return diff.toDouble() / maxLen
    }

    /** هل التصحيح طفيف؟ (أقل من ثلث النص — آمن للتطبيق الآلي) */
    fun isMinorEdit(before: String, after: String): Boolean =
        changeRatio(before, after) < 0.34

    /** التراجع عن آخر تصحيح. */
    fun undo(): String? {
        if (history.isEmpty()) return null
        val last = history.removeAt(history.size - 1)
        return last.first
    }

    fun historyCount(): Int = history.size
}
