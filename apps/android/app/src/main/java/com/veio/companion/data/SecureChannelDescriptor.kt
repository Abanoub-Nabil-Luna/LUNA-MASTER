package com.veio.companion.data

/**
 * وصف القناة الآمنة: يحدد خوارزميات مقبولة للقناة بين الرفيق
 * والخادم المحلي، ويرفض الإدخالات الضعيفة قبل أي تبادل مفاتيح.
 */
class SecureChannelDescriptor {
    data class Descriptor(
        val kdf: String,        // e.g. HKDF-SHA256
        val aead: String,       // e.g. AES-256-GCM
        val keyBits: Int,
        val nonceBytes: Int,
        val requireLocalhost: Boolean
    )

    private val allowedKdf = setOf("HKDF-SHA256", "HKDF-SHA512")
    private val allowedAead = setOf("AES-256-GCM", "CHACHA20-POLY1305")

    fun validate(d: Descriptor): List<String> {
        val errors = mutableListOf<String>()
        if (d.kdf !in allowedKdf) errors.add("KDF غير مدعوم: " + d.kdf)
        if (d.aead !in allowedAead) errors.add("AEAD غير مدعوم: " + d.aead)
        if (d.keyBits != 256) errors.add("طول المفتاح يجب 256 بت")
        if (d.nonceBytes != 12) errors.add("الـnonce يجب 12 بايت")
        if (!d.requireLocalhost) errors.add("القناة يجب أن تُصر على localhost فقط")
        return errors
    }

    fun recommended(): Descriptor = Descriptor("HKDF-SHA256", "AES-256-GCM", 256, 12, true)

    fun isAcceptable(d: Descriptor): Boolean = validate(d).isEmpty()

    /** مقارنة بصمات بزمن ثابت تقريبي (لا تسرّب طولًا مفيدًا). */
    fun fingerprintsMatch(a: String, b: String): Boolean {
        if (a.length != b.length) return false
        var diff = 0
        for (i in a.indices) diff = diff or (a[i].code xor b[i].code)
        return diff == 0
    }
}
