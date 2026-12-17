package com.veio.companion.data

/**
 * سرعات تشغيل الرسائل الصوتية: مجموعة محصورة (1x/1.5x/2x)،
 * تقدم موضع بسرعة معينة، وقفزة للأمام/الخلف بثواني ثابتة.
 */
class VoiceNoteSpeedModel {
    val allowed = listOf(1.0f, 1.5f, 2.0f)

    var index: Int = 0
        private set

    fun current(): Float = allowed[index]

    fun cycle(): Float {
        index = (index + 1) % allowed.size
        return current()
    }

    fun setSpeed(s: Float): Boolean {
        val i = allowed.indexOf(s)
        if (i < 0) return false
        index = i
        return true
    }

    /** موضع جديد بعد دلتا زمنية بالسرعة الحالية. */
    fun advance(positionMs: Long, deltaMs: Long, durationMs: Long): Long {
        require(durationMs > 0) { "مدة غير صالحة" }
        val raw = positionMs + (deltaMs * current()).toLong()
        return raw.coerceIn(0, durationMs)
    }

    fun skipForward(positionMs: Long, durationMs: Long, seconds: Int = 15): Long =
        advance(positionMs, seconds * 1000L, durationMs)

    fun skipBackward(positionMs: Long, durationMs: Long, seconds: Int = 10): Long =
        advance(positionMs, -seconds * 1000L, durationMs)

    fun finished(positionMs: Long, durationMs: Long): Boolean =
        positionMs >= durationMs
}
