package com.veio.companion.data

/**
 * مسجّل رسائل صوتية (نموذج): جلسة تسجيل بحد أقصى 10 دقائق،
 * عدّاد مقاطع صمت، إيقاف مؤقت/استئناف، وملخص جلسة عربي.
 * لا يلمس الميكروفون — آلة حالات فقط.
 */
class VoiceNoteRecorderModel(private val maxDurationMs: Long = 600_000L) {
    init { require(maxDurationMs in 1_000..600_000) { "الحد 1ث..10د" } }

    enum class State { IDLE, RECORDING, PAUSED, FINISHED }

    var state: State = State.IDLE
        private set
    private var elapsedMs = 0L
    private var silenceSegments = 0
    private var lastTick = 0L

    fun start(nowMs: Long): Boolean {
        if (state != State.IDLE) return false
        state = State.RECORDING
        elapsedMs = 0
        silenceSegments = 0
        lastTick = nowMs
        return true
    }

    /** تحديث زمني عند كل عينة زمنية من الواجهة. */
    fun tick(nowMs: Long): Boolean {
        if (state != State.RECORDING) return false
        val delta = (nowMs - lastTick).coerceAtLeast(0)
        lastTick = nowMs
        elapsedMs += delta
        if (elapsedMs >= maxDurationMs) {
            state = State.FINISHED
            return false // بلغ الحد
        }
        return true
    }

    /** كشف صمت من مستوى العينة (مقارنة بعتبة ممررة). */
    fun reportSample(level: Int, silenceThreshold: Int): Boolean {
        if (state != State.RECORDING) return false
        if (level < silenceThreshold) { silenceSegments += 1; return true }
        return false
    }

    fun pause(): Boolean {
        if (state != State.RECORDING) return false
        state = State.PAUSED
        return true
    }

    fun resume(nowMs: Long): Boolean {
        if (state != State.PAUSED) return false
        state = State.RECORDING
        lastTick = nowMs
        return true
    }

    fun finish(): Long? {
        if (state != State.RECORDING && state != State.PAUSED) return null
        state = State.FINISHED
        return elapsedMs
    }

    /** ملخص عربي للجلسة. */
    fun summary(): String {
        val s = elapsedMs / 1000
        return "تسجيل " + (s / 60) + ":" + (s % 60).toString().padStart(2, '0') +
            "، مقاطع صمت: " + silenceSegments
    }

    fun elapsedMs(): Long = elapsedMs

    fun silenceCount(): Int = silenceSegments
}
