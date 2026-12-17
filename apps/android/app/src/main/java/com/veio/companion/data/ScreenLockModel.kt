package com.veio.companion.data

/**
 * قفل شاشة الخصوصية (نموذج): إخفاء المحتوى عند الخلفية،
 * مهلة إعادة قفل، ورمز PIN محلي (بلا تخزين صريح).
 */
class ScreenLockModel {
    enum class State { UNLOCKED, LOCKED }

    var state: State = State.LOCKED
        private set
    var hideOnBackground = true
        private set
    private var relockDelayMs = 30_000L
    private var lastBackgroundTs = 0L
    private var pinHash = 0

    /** ضبط PIN: 4-8 أرقام، يُخزَّن كبصمة hash فقط. */
    fun setPin(pin: String): Boolean {
        if (pin.length !in 4..8 || pin.any { !it.isDigit() }) return false
        pinHash = pin.hashCode()
        return true
    }

    fun hasPin(): Boolean = pinHash != 0

    fun setHideOnBackground(on: Boolean) { hideOnBackground = on }

    /** مهلة إعادة القفل: 5 ثوانٍ إلى 10 دقائق. */
    fun setRelockDelay(ms: Long): Boolean {
        if (ms < 5_000 || ms > 600_000) return false
        relockDelayMs = ms
        return true
    }

    fun relockDelayMs(): Long = relockDelayMs

    fun onBackground(ts: Long) {
        lastBackgroundTs = ts
        if (hideOnBackground) state = State.LOCKED
    }

    /** هل يجب إعادة القفل بعد عودة التطبيق من الخلفية؟ */
    fun shouldRelock(onForegroundTs: Long): Boolean {
        if (state == State.LOCKED) return true
        return onForegroundTs - lastBackgroundTs > relockDelayMs
    }

    fun unlock(pin: String): Boolean {
        if (pinHash == 0) return true // بلا PIN = فتح حر
        if (pin.hashCode() == pinHash) { state = State.UNLOCKED; return true }
        return false
    }

    fun lock() { state = State.LOCKED }
}
