package com.veio.companion.data

/**
 * سياسة قفل التطبيق: بعد مدة خمول تطلب فتحًا (رمز/بصمة في طبقة
 * Android — هنا القرار فقط). القرارات: قفل فوري عند الخروج، مهلة
 * سماح عند العودة السريعة، قفل بعد الخمول.
 */
class CompanionAppLockPolicy(
    private val graceMs: Long = 60_000,       // دقيقة سماح بعد الخروج
    private val idleLockMs: Long = 5 * 60_000 // قفل بعد 5 دقائق خمول
) {
    init {
        require(graceMs >= 0) { "مهلة السماح غير سالبة" }
        require(idleLockMs > 0) { "مهلة الخمول موجبة" }
    }

    enum class State { UNLOCKED, GRACE, LOCKED }

    private var state = State.UNLOCKED
    private var exitedAtMs = 0L
    private var lastInteractionMs = 0L

    /** المستخدم خرج من التطبيق. */
    fun onExit(nowMs: Long) {
        if (state == State.UNLOCKED) {
            exitedAtMs = nowMs
            state = State.GRACE
        }
    }

    /** المستخدم عاد: قرار فوري. */
    fun onResume(nowMs: Long): Boolean = when (state) {
        State.UNLOCKED -> true
        State.GRACE -> {
            if (nowMs - exitedAtMs <= graceMs) true
            else { state = State.LOCKED; false }
        }
        State.LOCKED -> false
    }

    /** تفاعل مستخدم (يمنع قفل الخمول). */
    fun onInteraction(nowMs: Long) {
        if (state == State.UNLOCKED) lastInteractionMs = nowMs
    }

    /** فحص دوري: هل حان وقت القفل بالخمول؟ */
    fun checkIdle(nowMs: Long): Boolean {
        if (state != State.UNLOCKED) return false
        if (lastInteractionMs == 0L) return false
        if (nowMs - lastInteractionMs >= idleLockMs) {
            state = State.LOCKED
            return true
        }
        return false
    }

    /** فتح ناجح. */
    fun unlock(nowMs: Long) {
        state = State.UNLOCKED
        lastInteractionMs = nowMs
        exitedAtMs = 0
    }

    fun current(): State = state

    /** قفل فوري بطلب المالك. */
    fun lockNow() { state = State.LOCKED }
}
