package com.veio.companion.data

/**
 * خطوة في جولة إرشادية: عنوان ونص وموضع الفقاعة بالنسبة
 * للعنصر الهدف، وتنقل أمامي/خلفي مغلق.
 */
class TourStepModel(
    private val steps: List<Step>
) {
    data class Step(
        val featureId: String,
        val title: String,
        val body: String,
        val targetHint: String,
        val bubbleBelow: Boolean
    )

    private var cursor = 0

    init {
        steps.forEach { s ->
            require(s.title.isNotBlank() && s.body.isNotBlank()) { "خطوة ناقصة" }
            require(s.targetHint.isNotBlank()) { "هدف فارغ" }
        }
    }

    fun current(): Step? = steps.getOrNull(cursor)

    fun hasNext(): Boolean = cursor < steps.size - 1
    fun hasPrevious(): Boolean = cursor > 0

    fun next(): Step? {
        if (!hasNext()) return null
        cursor++
        return current()
    }

    fun previous(): Step? {
        if (!hasPrevious()) return null
        cursor--
        return current()
    }

    fun restart(): Step? {
        cursor = 0
        return current()
    }

    fun totalSteps(): Int = steps.size
    fun stepNumber(): Int = cursor + 1

    /** تلميح موضع الفقاعة النهائي: أسفل الهدف أو فوقه. */
    fun bubblePlacement(): String =
        if (steps.getOrNull(cursor)?.bubbleBelow == true) "أسفل العنصر" else "فوق العنصر"
}
