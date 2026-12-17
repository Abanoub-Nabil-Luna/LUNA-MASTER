package com.veio.companion.data

/**
 * نص وسيط للرسائل الصوتية: حالة (بانتظار/جارٍ/جاهز/فشل)،
 * ثقة لكل مقطع، وإعادة بناء النص الكامل من المقاطع.
 * لا يفترض وجود محرك تمييز فعلي — بنية استقبال فقط.
 */
class VoiceTranscriptPlaceholder {
    enum class State { WAITING, PROCESSING, READY, FAILED }

    data class Segment(val index: Int, val text: String, val confidence: Double)

    private val segments = mutableListOf<Segment>()
    var state: State = State.WAITING
        private set

    fun begin(): Boolean {
        if (state == State.PROCESSING) return false
        segments.clear()
        state = State.PROCESSING
        return true
    }

    fun addSegment(text: String, confidence: Double): Boolean {
        if (state != State.PROCESSING) return false
        if (text.isBlank()) return false
        if (confidence < 0.0 || confidence > 1.0) return false
        segments.add(Segment(segments.size, text.trim(), confidence))
        return true
    }

    fun finish(): String? {
        if (state != State.PROCESSING) return null
        if (segments.isEmpty()) { state = State.FAILED; return null }
        state = State.READY
        return segments.joinToString(" ") { it.text }
    }

    fun fail() { if (state == State.PROCESSING) state = State.FAILED }

    /** متوسط الثقة للمقاطع المسجلة. */
    fun averageConfidence(): Double =
        if (segments.isEmpty()) 0.0 else segments.sumOf { it.confidence } / segments.size

    /** مقاطع منخفضة الثقة تحت عتبة، لمراجعة المستخدم. */
    fun lowConfidence(threshold: Double): List<Segment> =
        segments.filter { it.confidence < threshold }

    fun segmentCount(): Int = segments.size

    fun reset() { segments.clear(); state = State.WAITING }
}
