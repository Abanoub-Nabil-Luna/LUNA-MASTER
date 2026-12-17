package com.veio.companion.data

/**
 * مؤقت قفل تلقائي: بعد فترة خمول محصورة يُقفل التطبيق،
 * وتفاعل المستخدم يمدد المؤقت. قرار مغلق بالزمن.
 */
class AutoLockTimer(private val idleMs: Long = 5 * 60_000) {
    init {
        require(idleMs in 15_000..60 * 60_000) { "فترة خمول خارج النطاق" }
    }

    private var lastActivityMs = 0L
    var locked: Boolean = false
        private set

    fun onTouch(nowMs: Long) {
        lastActivityMs = nowMs
        if (locked) locked = false
    }

    /** فحص دوري: يقفل عند تجاوز الخمول. */
    fun tick(nowMs: Long): Boolean {
        if (!locked && lastActivityMs > 0 && nowMs - lastActivityMs >= idleMs) {
            locked = true
        }
        return locked
    }

    fun remainingMs(nowMs: Long): Long {
        if (locked) return 0
        if (lastActivityMs == 0L) return idleMs
        return (idleMs - (nowMs - lastActivityMs)).coerceAtLeast(0)
    }

    fun forceLock() { locked = true }
}
