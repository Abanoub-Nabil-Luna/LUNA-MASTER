package com.veio.companion.data

/**
 * رادار أمان بسيط لشاشة الحالة: مؤشرات (اتصال، رمز، حصة،
 * مساحة) بدرجات 0-2، مجموع، وتوصية نصية بأضعف مؤشر.
 */
class SafetyRadarModel {
    data class Indicator(val id: String, var score: Int)

    private val indicators = linkedMapOf(
        "conn" to Indicator("الاتصال", 2),
        "token" to Indicator("رمز الجهاز", 2),
        "quota" to Indicator("الحصة", 2),
        "storage" to Indicator("المساحة", 2)
    )

    fun set(id: String, score: Int): Boolean {
        val i = indicators[id] ?: return false
        if (score !in 0..2) return false
        i.score = score
        return true
    }

    fun scoreOf(id: String): Int = indicators[id]?.score ?: -1

    fun total(): Int = indicators.values.sumOf { it.score }

    fun maxTotal(): Int = indicators.size * 2

    /** أضعف مؤشر (أدنى درجة). */
    fun weakest(): Indicator? = indicators.values.minByOrNull { it.score }

    /** توصية نصية عربية. */
    fun recommendation(): String {
        val w = weakest() ?: return "كل شيء سليم"
        return when (w.score) {
            2 -> "كل المؤشرات في أفضل حال"
            1 -> "انتبه لـ: " + w.id
            else -> "يتطلب إجراء عاجل: " + w.id
        }
    }
}
