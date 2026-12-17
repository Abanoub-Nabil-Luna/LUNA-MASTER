package com.veio.companion.data

/**
 * مؤشرات إزعاج محلية (نموذج): كشف تكرار نص، روابط مشبوهة،
 * حروف مكررة، وحساب درجة خطر 0-3 بقرارات عربية.
 */
class SpamHintModel {
    private val suspiciousLink = Regex("(?i)(http://|bit\\.ly|t\\.co|\\.xyz|\\.top)")

    /** درجة خطر 0..3: 0 سليم، 3 شبه مؤكد إزعاج. */
    fun riskScore(text: String): Int {
        if (text.isBlank()) return 0
        var score = 0
        if (suspiciousLink.containsMatchIn(text)) score += 2
        if (hasShouting(text)) score += 1
        if (repeatedWords(text)) score += 1
        return score.coerceAtMost(3)
    }

    private fun hasShouting(text: String): Boolean {
        val letters = text.filter { it.isLetter() }
        if (letters.length < 10) return false
        val upper = letters.count { it.isUpperCase() }
        return upper * 100 > letters.length * 70
    }

    private fun repeatedWords(text: String): Boolean {
        val words = text.trim().split(Regex("\\s+"))
        if (words.size < 4) return false
        val counts = words.groupingBy { it }.eachCount()
        return counts.values.any { it >= 3 }
    }

    /** نصيحة عربية حسب الدرجة. */
    fun advice(score: Int): String = when (score) {
        0 -> "يبدو رسالة عادية"
        1 -> "انتبه: نمط مشبوه طفيف"
        2 -> "احذر: روابط أو صيغ مشبوهة"
        else -> "خطر عالٍ: لا تضغط أي رابط"
    }

    /** هل يحجب تلقائيًا؟ (الدرجة 3 فقط) */
    fun shouldAutoBlock(score: Int): Boolean = score >= 3
}
