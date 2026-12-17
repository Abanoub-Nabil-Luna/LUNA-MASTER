package com.veio.companion.data

/**
 * حالة المصافحة مع الخادم: آلة حالات مغلق — HELLO → CHALLENGE →
 * VERIFIED، مع مهلة وانتهاء. بلا شبكة هنا: كل خطوة مدفوعة بنتيجة
 * من طبقة النقل، والانتقالات المغلقة تمنع القفز.
 */
class CompanionHandshakeState(
    private val timeoutMs: Long = 10_000
) {
    enum class State { IDLE, HELLO_SENT, CHALLENGE_RECEIVED, VERIFIED, FAILED, TIMED_OUT }

    data class Step(val from: State, val to: State?, val reason: String)

    private var state: State = State.IDLE
    private var stepAtMs: Long = 0L

    fun current(): State = state

    fun helloSent(nowMs: Long): Step {
        if (state != State.IDLE) return Step(state, null, "hello من حالة غير IDLE")
        state = State.HELLO_SENT; stepAtMs = nowMs
        return Step(State.IDLE, State.HELLO_SENT, "أُرسل hello")
    }

    fun challengeReceived(nowMs: Long): Step {
        if (state != State.HELLO_SENT) return Step(state, null, "تحدي بلا hello")
        if (nowMs - stepAtMs > timeoutMs) {
            state = State.TIMED_OUT
            return Step(State.HELLO_SENT, State.TIMED_OUT, "تجاوزت مهلة hello")
        }
        state = State.CHALLENGE_RECEIVED; stepAtMs = nowMs
        return Step(State.HELLO_SENT, State.CHALLENGE_RECEIVED, "وصل التحدي")
    }

    fun verified(nowMs: Long): Step {
        if (state != State.CHALLENGE_RECEIVED) return Step(state, null, "تحقق بلا تحدي")
        if (nowMs - stepAtMs > timeoutMs) {
            state = State.TIMED_OUT
            return Step(State.CHALLENGE_RECEIVED, State.TIMED_OUT, "تجاوزت مهلة التحدي")
        }
        state = State.VERIFIED; stepAtMs = nowMs
        return Step(State.CHALLENGE_RECEIVED, State.VERIFIED, "تم التحقق")
    }

    fun fail(reason: String): Step {
        val from = state
        state = State.FAILED
        return Step(from, State.FAILED, reason.take(100))
    }

    fun reset() {
        state = State.IDLE; stepAtMs = 0
    }

    /** هل يمكن بدء طلبات بيانات الآن؟ */
    fun readyForRequests(): Boolean = state == State.VERIFIED
}
