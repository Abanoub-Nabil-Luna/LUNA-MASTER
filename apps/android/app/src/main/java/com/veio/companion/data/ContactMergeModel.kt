package com.veio.companion.data

/**
 * اقتراح دمج جهات اتصال مكررة: تطبيع أسماء وأرقام (مسافات،
 * رموز، رمز دولة موحد) ثم مقارنة تشابه — مغلق وقابل للاختبار.
 */
class ContactMergeModel(
    private val nameSimilarityThreshold: Double = 0.8
) {
    init {
        require(nameSimilarityThreshold in 0.5..1.0) { "عتبة التشابه معقولة" }
    }

    /** تطبيع رقم: أرقام فقط مع توحيد رمز دولة محلي افتراضي. */
    fun normalizePhone(raw: String, defaultCountryCode: String = "20"): String {
        val digits = raw.filter { it.isDigit() }
        if (digits.isEmpty()) return ""
        return if (digits.startsWith("00")) digits.drop(2)
        else if (digits.startsWith("0")) defaultCountryCode + digits.drop(1)
        else digits
    }

    /** تطبيع اسم: إزالة تشكيل بسيط وتوحيد فراغات. */
    fun normalizeName(name: String): String =
        name.replace("\u064B", "").replace("\u064C", "").replace("\u064D", "")
            .replace("\u064E", "").replace("\u064F", "").replace("\u0650", "")
            .replace("\u0651", "").replace("\u0652", "")
            .replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
            .replace("ة", "ه").replace("ى", "ي")
            .trim().split(Regex(" +")).joinToString(" ")

    /** تشابه أسماء تقريبي: نسبة الأحرف المتشابهة بالترتيب (LCS مبسط). */
    fun nameSimilarity(a: String, b: String): Double {
        val x = normalizeName(a)
        val y = normalizeName(b)
        if (x.isEmpty() || y.isEmpty()) return 0.0
        val n = x.length; val m = y.length
        val dp = Array(n + 1) { IntArray(m + 1) }
        for (i in 1..n) for (j in 1..m) {
            dp[i][j] = if (x[i - 1] == y[j - 1]) dp[i - 1][j - 1] + 1
                       else maxOf(dp[i - 1][j], dp[i][j - 1])
        }
        return (2.0 * dp[n][m]) / (n + m)
    }

    /** هل يُقترح الدمج؟ (تشابه اسم عالٍ وأرقام متطابقة بعد التطبيع) */
    fun shouldMerge(nameA: String, phoneA: String, nameB: String, phoneB: String): Boolean {
        val pa = normalizePhone(phoneA)
        val pb = normalizePhone(phoneB)
        if (pa.isEmpty() || pb.isEmpty() || pa != pb) return false
        return nameSimilarity(nameA, nameB) >= nameSimilarityThreshold
    }

    /** نص الاقتراح للعرض. */
    fun suggestionText(nameA: String, nameB: String): String =
        "قد يكونا نفس الشخص: " + nameA.trim() + " و " + nameB.trim()
}
