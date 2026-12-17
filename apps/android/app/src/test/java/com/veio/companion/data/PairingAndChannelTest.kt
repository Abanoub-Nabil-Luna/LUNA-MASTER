package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PairingQrPayloadTest {

    private val q = PairingQrPayload()
    private val p = PairingQrPayload.Payload(1, "127.0.0.1", 8765, "dev-1", "abcdef0123456789", 1000)

    @Test
    fun roundTrip() {
        val enc = q.encode(p)
        val dec = q.decode(enc)
        assertEquals(p, dec)
        assertTrue(enc.startsWith("veio-pair:"))
    }

    @Test
    fun rejectsWrongPrefix() {
        assertNull(q.decode("other:1|a|1|b|c|1"))
    }

    @Test
    fun rejectsBadPort() {
        assertNull(q.decode("veio-pair:1|host|99999|dev|abcdef0123456789|100"))
    }

    @Test
    fun rejectsBadFingerprint() {
        assertNull(q.decode("veio-pair:1|host|80|dev|short|100"))
    }

    @Test
    fun rejectsWrongVersion() {
        assertNull(q.decode("veio-pair:2|host|80|dev|abcdef0123456789|100"))
    }

    @Test
    fun rejectsWrongFieldCount() {
        assertNull(q.decode("veio-pair:1|host|80|dev|abcdef0123456789"))
    }

    @Test
    fun freshness() {
        assertTrue(q.isFresh(p, 999))
        assertFalse(q.isFresh(p, 1000))
    }

    @Test(expected = IllegalArgumentException::class)
    fun encodeBadPortThrows() {
        q.encode(p.copy(port = 0))
    }
}

class SecureChannelDescriptorTest {

    private val d = SecureChannelDescriptor()

    @Test
    fun recommendedIsAcceptable() {
        assertTrue(d.isAcceptable(d.recommended()))
    }

    @Test
    fun rejectsNonLocalhost() {
        val bad = d.recommended().copy(requireLocalhost = false)
        val errs = d.validate(bad)
        assertTrue(errs.any { it.contains("localhost") })
        assertFalse(d.isAcceptable(bad))
    }

    @Test
    fun rejectsWeakKdf() {
        val bad = d.recommended().copy(kdf = "MD5")
        assertTrue(d.validate(bad).isNotEmpty())
    }

    @Test
    fun rejectsShortKey() {
        val bad = d.recommended().copy(keyBits = 128)
        assertTrue(d.validate(bad).any { it.contains("256") })
    }

    @Test
    fun constantTimeCompare() {
        assertTrue(d.fingerprintsMatch("abcd", "abcd"))
        assertFalse(d.fingerprintsMatch("abcd", "abce"))
        assertFalse(d.fingerprintsMatch("abc", "abcd"))
    }
}
