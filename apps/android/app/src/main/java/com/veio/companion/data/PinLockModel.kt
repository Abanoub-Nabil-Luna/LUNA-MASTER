package com.veio.companion.data

/**
 * قفل PIN محلي للرفيق: تخزين تجزئة بسيطة (بلا نص صريح)،
 * تحقق بمحاولات محدودة، وقفل مؤقت متزايد بعد الفشل.
 * ملاحظة صادقة: تجزئة بسيطة للعرض — التشفير القوي على الجهاز
 * يبقى بند قبول لاحق (KeyStore محجوب هنا).
 */
class PinLockModel(
    private val maxAttempts: Int = 3,
    private val baseLockMs: Long = 30_000
) {
    private var salt: String = ""
    private var hash: String = ""
    private var attempts = 0
    private var lockedUntilMs = 0L

    fun setPin(pin: String, nowMs: Long): Boolean {
        if (!validShape(pin)) return false
        salt = saltFor(nowMs)
        hash = simpleHash(pin + salt)
        attempts = 0
        lockedUntilMs = 0
        return true
    }

    fun hasPin(): Boolean = hash.isNotEmpty()

    private fun validShape(pin: String): Boolean =
        pin.length in 4..8 && pin.all { it.isDigit() }

    private fun saltFor(nowMs: Long): String = (nowMs.toString() + "#veio").takeLast(12)

    private fun simpleHash(s: String): String {
        var h = 7
        for (c in s) h = (h * 31 + c.code) and 0x7FFFFFFF
        return h.toString(16).padStart(8, '0')
    }

    fun isLocked(nowMs: Long): Boolean = nowMs < lockedUntilMs

    /** محاولة فتح: false عند فشل، وقفل مؤقت عند استنفاد المحاولات. */
    fun unlock(pin: String, nowMs: Long): Boolean {
        if (!hasPin()) return false
        if (isLocked(nowMs)) return false
        if (!validShape(pin) || simpleHash(pin + salt) != hash) {
            attempts++
            if (attempts >= maxAttempts) {
                lockedUntilMs = nowMs + baseLockMs * attempts
                attempts = 0
            }
            return false
        }
        attempts = 0
        lockedUntilMs = 0
        return true
    }

    fun lockedForMs(nowMs: Long): Long = (lockedUntilMs - nowMs).coerceAtLeast(0)

    fun clearPin(): Boolean {
        if (!hasPin()) return false
        hash = ""
        salt = ""
        return true
    }
}
