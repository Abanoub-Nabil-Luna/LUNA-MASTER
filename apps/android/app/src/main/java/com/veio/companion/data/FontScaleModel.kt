package com.veio.companion.data

/**
 * مقياس خط الوصولية: قيمة محصورة بخطوات ثابتة، تأثيره على
 * أسطر الرسالة والترويسات، ونص الوصف. مغلق وقابل للاختبار.
 */
class FontScaleModel(
    private val steps: List<Double> = listOf(0.85, 1.0, 1.15, 1.3, 1.6)
) {
    init {
        require(steps.isNotEmpty() && steps.all { it in 0.5..2.0 }) { "خطوات غير منطقية" }
    }

    private var index = steps.indexOfFirst { it == 1.0 }.let { if (it < 0) 0 else it }

    /** القيمة الحالية. */
    fun current(): Double = steps[index]

    /** تكبير درجة (بحد أعلى). */
    fun increase(): Double {
        if (index < steps.size - 1) index++
        return current()
    }

    /** تصغير درجة (بحد أدنى). */
    fun decrease(): Double {
        if (index > 0) index--
        return current()
    }

    /** أعلى أسطر الرسالة في الفقاعة: يزداد مع المقياس بسقف 8. */
    fun maxBubbleLines(): Int = (4.0 * current()).toInt().coerceIn(2, 8)

    /** حجم نص الترويسة أقل تأثرًا: نصف التأثير فقط. */
    fun headerScale(): Double = 1.0 + (current() - 1.0) / 2.0

    /** إعادة التعيين إلى 1.0. */
    fun reset(): Double {
        index = steps.indexOfFirst { it == 1.0 }.let { if (it < 0) 0 else it }
        return current()
    }

    /** وصف عربي للقيمة. */
    fun describe(): String = when {
        current() < 1.0 -> "خط صغير"
        current() == 1.0 -> "خط افتراضي"
        current() < 1.5 -> "خط مكبّر"
        else -> "خط كبير جدًا"
    }
}
