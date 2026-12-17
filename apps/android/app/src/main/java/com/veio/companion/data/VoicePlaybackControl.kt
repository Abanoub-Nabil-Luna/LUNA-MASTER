package com.veio.companion.data

/**
 * تحكم تشغيل الرسائل الصوتية: آلة حالات تشغيل واحدة (إيقاف مؤقت/
 * استئناف/تقديم/إعادة من البداية) بأزمنة محقونة — بلا MediaPlayer
 * هنا: هذا العقد الذي تنفذه طبقة Android.
 */
class VoicePlaybackControl(
    private val totalMs: Long
) {
    init { require(totalMs > 0) { "المدة الكلية موجبة" } }

    enum class State { IDLE, PLAYING, PAUSED, FINISHED }

    enum class Jump { FORWARD_10, FORWARD_30, BACK_10, START }

    private var state = State.IDLE
    private var positionMs = 0L

    fun current(): State = state
    fun position(): Long = positionMs

    fun play(nowMs: Long): Boolean {
        if (state == State.PLAYING) return false
        if (state == State.FINISHED) { positionMs = 0 }
        state = State.PLAYING
        return true
    }

    fun pause(): Boolean {
        if (state != State.PLAYING) return false
        state = State.PAUSED
        return true
    }

    /** تحديث موضع من المشغل الحقيقي (كل ثانية). */
    fun syncPosition(ms: Long) {
        positionMs = ms.coerceIn(0, totalMs)
        if (positionMs >= totalMs) state = State.FINISHED
    }

    fun jump(j: Jump): Long = when (j) {
        Jump.FORWARD_10 -> seek(positionMs + 10_000)
        Jump.FORWARD_30 -> seek(positionMs + 30_000)
        Jump.BACK_10 -> seek(positionMs - 10_000)
        Jump.START -> seek(0)
    }

    private fun seek(ms: Long): Long {
        positionMs = ms.coerceIn(0, totalMs)
        if (positionMs >= totalMs) state = State.FINISHED
        return positionMs
    }

    /** نسبة التقدم 0..100 للشريط. */
    fun progressPercent(): Int = ((positionMs * 100) / totalMs).toInt()

    fun reset() {
        state = State.IDLE
        positionMs = 0
    }
}
