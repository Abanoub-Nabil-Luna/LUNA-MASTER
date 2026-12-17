package com.veio.companion.data

/**
 * سرعات التشغيل: قائمة مغلقة (0.75x..2x) مع دورة زر السرعة، وقرار
 * "سرعة مقترحة" بحسب طول التسجيل (القصيرة تبقى 1x).
 */
class VoiceSpeedPolicy {

    val speeds = listOf(0.75f, 1.0f, 1.25f, 1.5f, 2.0f)

    fun isValid(s: Float): Boolean = s in speeds

    /** الدورة التالية بعد الحالية (1.0f أولًا). */
    fun next(current: Float): Float {
        val idx = speeds.indexOf(current)
        return if (idx < 0 || idx == speeds.size - 1) speeds[1] else speeds[idx + 1]
    }

    /** مقترح بحسب المدة: أقل من دقيقة 1x، حتى 3 دقائق 1.25x، أطول 1.5x. */
    fun suggested(totalMs: Long): Float = when {
        totalMs < 60_000 -> 1.0f
        totalMs <= 3 * 60_000 -> 1.25f
        else -> 1.5f
    }

    fun label(s: Float): String = when (s) {
        0.75f -> "بطيئة ¾"
        1.0f -> "عادية"
        1.25f -> "أسرع قليلًا"
        1.5f -> "أسرع"
        2.0f -> "الأسرع"
        else -> "غير معروفة"
    }

    /** الوقت المتوقع للإنهاء بالسرعة. */
    fun estimatedRemainingMs(totalMs: Long, positionMs: Long, speed: Float): Long {
        require(speed > 0) { "السرعة موجبة" }
        val remaining = (totalMs - positionMs).coerceAtLeast(0)
        return (remaining / speed).toLong()
    }
}
