package com.veio.companion.data

/**
 * رمز إلغاء تعاوني: يفحصه العامل بين الخطوات، مع سبب إلغاء
 * ومهلة سماح قصيرة لإنهاء نظيف. بلا خيوط — حالة تُفحص.
 */
class CancelTokenModel {
    enum class Phase { ACTIVE, CANCEL_REQUESTED, FINISHED }

    var phase: Phase = Phase.ACTIVE
        private set
    var reason: String = ""
        private set
    var graceUntilMs: Long = 0
        private set

    fun requestCancel(reason: String, nowMs: Long, graceMs: Long = 2_000): Boolean {
        if (phase != Phase.ACTIVE) return false
        if (reason.isBlank()) return false
        this.reason = reason
        this.graceUntilMs = nowMs + graceMs
        phase = Phase.CANCEL_REQUESTED
        return true
    }

    /** هل يجب على العامل التوقف الآن (انتهت المهلة)؟ */
    fun shouldStop(nowMs: Long): Boolean =
        phase == Phase.CANCEL_REQUESTED && nowMs >= graceUntilMs

    /** العامل أنهى نظيفًا. */
    fun finish(): Boolean {
        if (phase == Phase.FINISHED) return false
        phase = Phase.FINISHED
        return true
    }

    fun isActive(): Boolean = phase == Phase.ACTIVE
}
