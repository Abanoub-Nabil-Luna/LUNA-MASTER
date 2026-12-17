package com.veio.companion.data

/**
 * رمز إقران بين الهاتف والخادم المحلي (نموذج): رمز 6 خانات،
 * صلاحية محدودة، حد محاولات، ومقارنة زمن-ثابتة يدوية.
 */
class PairingCodeModel(private val ttlMs: Long = 120_000L) {
    init { require(ttlMs in 30_000..600_000) { "الصلاحية 30ث..10د" } }

    private var code: String? = null
    private var issuedTs = 0L
    private var attempts = 0
    private val maxAttempts = 5
    var pairedDeviceId: String? = null
        private set

    /** توليد رمز من ممرر (حتمي للاختبار) أو رقمي 6 خانات. */
    fun issue(codeValue: String, nowMs: Long): Boolean {
        if (codeValue.length != 6 || codeValue.any { !it.isDigit() }) return false
        code = codeValue
        issuedTs = nowMs
        attempts = 0
        pairedDeviceId = null
        return true
    }

    fun isExpired(nowMs: Long): Boolean =
        code == null || nowMs - issuedTs > ttlMs

    /** تحقق بمقارنة أحرف زمن-ثابتة (لا تقارن سلاسل مباشرة). */
    fun verify(candidate: String, nowMs: Long, deviceId: String): Boolean {
        val expected = code ?: return false
        if (attempts >= maxAttempts) return false
        attempts += 1
        if (isExpired(nowMs)) return false
        if (candidate.length != expected.length) return false
        var diff = 0
        for (i in expected.indices) {
            diff = diff or (expected[i].code xor candidate[i].code)
        }
        if (diff != 0) return false
        pairedDeviceId = deviceId
        return true
    }

    fun attemptsLeft(): Int = (maxAttempts - attempts).coerceAtLeast(0)

    fun revoke() { code = null; pairedDeviceId = null }
}
