package com.veio.companion.data

/**
 * حمولة رمز QR للإقران: نص محصور يرمّز نقطة النهاية المحلية
 * والمعرف ولمحة المفتاح العام. لا أسرار دائمة — المفتاح الخاص
 * لا يُكتب في QR أبدًا.
 */
class PairingQrPayload(
    private val version: Int = 1
) {
    data class Payload(val version: Int, val host: String, val port: Int, val deviceId: String, val keyFingerprint: String, val expiresAtMs: Long)

    fun encode(p: Payload): String {
        require(p.host.isNotBlank()) { "مضيف فارغ" }
        require(p.port in 1..65535) { "منفذ خارج النطاق" }
        require(p.deviceId.isNotBlank()) { "معرف الجهاز فارغ" }
        require(p.keyFingerprint.length == 16) { "بصمة المفتاح يجب أن تكون 16 حرفًا" }
        require(p.expiresAtMs > 0) { "انتهاء غير صالح" }
        return "veio-pair:" + p.version + "|" + p.host + "|" + p.port + "|" + p.deviceId + "|" + p.keyFingerprint + "|" + p.expiresAtMs
    }

    fun decode(text: String): Payload? {
        if (!text.startsWith("veio-pair:")) return null
        val parts = text.removePrefix("veio-pair:").split('|')
        if (parts.size != 6) return null
        val version = parts[0].toIntOrNull() ?: return null
        if (version != this.version) return null
        val port = parts[2].toIntOrNull() ?: return null
        if (port !in 1..65535) return null
        val fp = parts[4]
        if (fp.length != 16) return null
        val exp = parts[5].toLongOrNull() ?: return null
        if (exp <= 0) return null
        if (parts[1].isBlank() || parts[3].isBlank()) return null
        return Payload(version, parts[1], port, parts[3], fp, exp)
    }

    /** هل الرمز صالح الآن؟ */
    fun isFresh(p: Payload, nowMs: Long): Boolean = p.expiresAtMs > nowMs
}
