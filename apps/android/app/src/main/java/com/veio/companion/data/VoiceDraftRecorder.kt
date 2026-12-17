package com.veio.companion.data

/**
 * مسودة تسجيل رسالة صوتية: آلة حالات (خامل→تسجيل→متوقف→جاهز)،
 * مدة قصوى محصورة، إلغاء يمسح، وحفظ يعيد مدة نهائية.
 * لا ميكروفون هنا — زمن ومحطات فقط.
 */
class VoiceDraftRecorder(
    private val maxDurationMs: Long = 10 * 60_000,
    private val minDurationMs: Long = 1_000
) {
    enum class State { IDLE, RECORDING, STOPPED, SAVED, CANCELLED }

    var state: State = State.IDLE
        private set
    var elapsedMs: Long = 0
        private set

    fun start(nowMs: Long): Boolean {
        if (state == State.RECORDING) return false
        state = State.RECORDING
        elapsedMs = 0
        return tick(nowMs)
    }

    /** نبضة زمن أثناء التسجيل: تُوقف تلقائيًا عند المدة القصوى. */
    fun tick(nowMs: Long): Boolean {
        if (state != State.RECORDING) return false
        elapsedMs = nowMs
        if (elapsedMs >= maxDurationMs) {
            state = State.STOPPED
            elapsedMs = maxDurationMs
            return false
        }
        return true
    }

    fun stop(): Boolean {
        if (state != State.RECORDING) return false
        state = State.STOPPED
        return true
    }

    fun cancel(): Boolean {
        if (state == State.SAVED || state == State.IDLE) return false
        state = State.CANCELLED
        elapsedMs = 0
        return true
    }

    /** حفظ: يتطلب مدة فوق الحد الأدنى وحالة متوقفة. */
    fun save(): Long? {
        if (state != State.STOPPED) return null
        if (elapsedMs < minDurationMs) return null
        state = State.SAVED
        return elapsedMs
    }

    fun canSend(): Boolean = state == State.SAVED

    fun reset() {
        state = State.IDLE
        elapsedMs = 0
    }
}
