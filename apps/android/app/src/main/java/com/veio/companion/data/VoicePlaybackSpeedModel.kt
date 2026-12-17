package com.veio.companion.data

/**
 * سرعة تشغيل الرسائل الصوتية: دورة سرعات محصورة، ثبات نسبة
 * الموضع عند تبديل السرعة، وحالة تخطي الصمت. مغلق — الوقت
 * والمدد تُمرر من الخارج.
 */
class VoicePlaybackSpeedModel(
    private val speeds: List<Double> = listOf(1.0, 1.25, 1.5, 2.0)
) {
    init {
        require(speeds.isNotEmpty() && speeds.all { it > 0.0 }) { "سرعات غير صالحة" }
    }

    private var index = 0
    var skipSilence: Boolean = false
        private set

    /** السرعة الحالية. */
    fun current(): Double = speeds[index]

    /** الضغط على زر السرعة: ينتقل للقادم دوريًا. */
    fun cycle(): Double {
        index = (index + 1) % speeds.size
        return current()
    }

    /** تحديد سرعة بعينها إن وُجدت. */
    fun select(speed: Double): Boolean {
        val i = speeds.indexOf(speed)
        if (i < 0) return false
        index = i
        return true
    }

    /**
     * موضع التشغيل بعد تبديل السرعة: النسبة داخل المقطع ثابتة،
     * فيُعاد حساب المللي ثانية بالسرعة الجديدة.
     */
    fun remapPosition(positionMillis: Long, oldSpeed: Double, newSpeed: Double): Long {
        require(positionMillis >= 0 && oldSpeed > 0.0 && newSpeed > 0.0) { "قيم غير صالحة" }
        val ratio = (positionMillis * oldSpeed) / 1000.0
        return ((ratio / newSpeed) * 1000.0).toLong()
    }

    /** تبديل تخطي الصمت. */
    fun toggleSkipSilence(): Boolean {
        skipSilence = !skipSilence
        return skipSilence
    }

    /** النص المعروض على الزر. */
    fun label(): String {
        val s = current()
        val text = if (s == s.toLong().toDouble()) s.toLong().toString() else s.toString()
        return text + "×"
    }
}
