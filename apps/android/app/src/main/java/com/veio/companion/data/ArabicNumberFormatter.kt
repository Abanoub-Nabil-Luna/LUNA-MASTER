package com.veio.companion.data

/**
 * تنسيق أرقام وتواريخ للواجهة العربية: أرقام عربية-هندية
 * اختياريًا، فواصل آمنة، وتواريخ ميلادية بصيغة ثابتة.
 */
class ArabicNumberFormatter(private val useArabicDigits: Boolean = true) {
    private val eastern = listOf('٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩')

    fun digits(n: Long): String {
        val s = n.toString()
        if (!useArabicDigits) return s
        return s.map { if (it.isDigit()) eastern[it - '0'] else it }.joinToString("")
    }

    /** حجم مقروء بوحدات عربية مع أرقام منسقة. */
    fun size(bytes: Long): String = when {
        bytes < 0 -> "—"
        bytes < 1024 -> digits(bytes) + " بايت"
        bytes < 1024 * 1024 -> digits(bytes / 1024) + " ك.ب"
        else -> digits(bytes / (1024 * 1024)) + " م.ب"
    }

    /** نسبة مئوية منسقة. */
    fun percent(p: Int): String {
        require(p in 0..100) { "نسبة خارج النطاق" }
        return digits(p.toLong()) + "٪"
    }

    /** تاريخ بصيغة ثابتة YYYY/MM/DD بأرقام منسقة. */
    fun date(y: Int, m: Int, d: Int): String {
        require(m in 1..12 && d in 1..31) { "تاريخ غير صالح" }
        val zero = if (useArabicDigits) '٠' else '0'
        return digits(y.toLong()) + "/" +
            digits(m.toLong()).padStart(2, zero) + "/" +
            digits(d.toLong()).padStart(2, zero)
    }
}
