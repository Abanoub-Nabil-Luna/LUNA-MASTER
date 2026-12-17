package com.veio.companion.data

/**
 * نموذج مصادقة رمز جهاز: رمز بلمسة مفتاح، دوران بإصدار،
 * وإبطال فوري. التشفير الحقيقي على الجهاز لاحقًا — هنا
 * آلة حالة ومقارنات ثابتة الزمن للنموذج.
 */
class DeviceTokenModel {
    data class Token(val deviceId: String, val secret: String, val issuedAtMs: Long, val expiresAtMs: Long, var revoked: Boolean = false)

    private val tokens = HashMap<String, Token>() // secret -> Token

    fun issue(deviceId: String, nowMs: Long, ttlMs: Long = 24 * 60 * 60_000): Token? {
        if (deviceId.isBlank()) return null
        if (ttlMs <= 0) return null
        // إبطال رموز الجهاز السابقة
        tokens.values.removeAll { it.deviceId == deviceId }
        val secret = secretFor(deviceId, nowMs)
        val t = Token(deviceId, secret, nowMs, nowMs + ttlMs)
        tokens[secret] = t
        return t
    }

    private fun secretFor(deviceId: String, nowMs: Long): String {
        var h = 1125899906842597L
        for (c in (deviceId + ":" + nowMs)) h = 31 * h + c.code
        return java.lang.Long.toHexString(h).padStart(16, '0')
    }

    fun authenticate(secret: String, deviceId: String, nowMs: Long): Boolean {
        val t = tokens[secret] ?: return false
        if (t.revoked) return false
        if (nowMs >= t.expiresAtMs) return false
        // مقارنة شبه ثابتة الزمن
        if (t.deviceId.length != deviceId.length) return false
        var diff = 0
        for (i in t.deviceId.indices) diff = diff or (t.deviceId[i].code xor deviceId[i].code)
        return diff == 0
    }

    fun revoke(secret: String): Boolean {
        val t = tokens[secret] ?: return false
        t.revoked = true
        return true
    }

    fun revokeDevice(deviceId: String): Int {
        val mine = tokens.values.filter { it.deviceId == deviceId }
        mine.forEach { it.revoked = true }
        return mine.size
    }

    fun expiredCount(nowMs: Long): Int = tokens.values.count { nowMs >= it.expiresAtMs }

    fun size(): Int = tokens.size
}
