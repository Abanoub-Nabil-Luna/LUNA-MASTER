package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EndpointCatalogTest {

    @Test
    fun localhostOnly() {
        assertTrue(EndpointCatalog.validateHost("127.0.0.1", 8765))
        assertTrue(EndpointCatalog.validateHost("localhost", 9000))
        assertFalse(EndpointCatalog.validateHost("192.168.1.5", 8765)) // شبكة ممنوعة
        assertFalse(EndpointCatalog.validateHost("example.com", 443))
        assertFalse(EndpointCatalog.validateHost("127.0.0.1", 80))    // منفذ محجوز
        assertFalse(EndpointCatalog.validateHost("127.0.0.1", 70000))
    }

    @Test
    fun knownPathsAndMethods() {
        assertTrue(EndpointCatalog.validateRequest("/api/companion/ping", "GET", 0))
        assertTrue(EndpointCatalog.validateRequest(
            "/api/companion/attachment", "POST", 1024))
        assertFalse(EndpointCatalog.validateRequest("/api/companion/ping", "POST", 0))
        assertFalse(EndpointCatalog.validateRequest("/api/unknown", "GET", 0))
        assertFalse(EndpointCatalog.validateRequest(
            "/api/companion/attachment", "POST", 11 * 1024 * 1024L)) // فوق السقف
    }

    @Test
    fun buildUrlOnlyForLocal() {
        assertEquals("http://127.0.0.1:8765/api/companion/ping",
            EndpointCatalog.buildUrl("127.0.0.1", 8765, "/api/companion/ping"))
        assertNull(EndpointCatalog.buildUrl("10.0.0.2", 8765, "/api/companion/ping"))
        assertNull(EndpointCatalog.buildUrl("127.0.0.1", 8765, "/api/hack"))
    }
}

class LocalUploadPolicyTest {

    private val policy = LocalUploadPolicy()

    @Test
    fun classification() {
        assertEquals(Pair("image", 10L * 1024 * 1024), policy.classify("صورة.PNG"))
        assertEquals(Pair("audio", 20L * 1024 * 1024), policy.classify("voice.ogg"))
        assertNull(policy.classify("script.exe"))
        assertNull(policy.classify("noext"))
        assertNull(policy.classify("end."))
    }

    @Test
    fun checkReasons() {
        assertNull(policy.check("pic.jpg", 1000)) // مسموح
        assertEquals("اسم ملف فارغ", policy.check("   ", 10))
        assertEquals("حجم غير صالح", policy.check("pic.jpg", 0))
        assertEquals("نوع ملف غير مسموح", policy.check("virus.exe", 10))
        assertTrue(policy.check("big.jpg", 11L * 1024 * 1024)?.startsWith("حجم أكبر") == true)
    }

    @Test
    fun requestHeadersOnlyForValid() {
        val h = policy.buildRequestHeaders("note.ogg", 2048)
        assertEquals("audio", h?.get("X-Attachment-Kind"))
        assertEquals("2048", h?.get("Content-Length"))
        assertNull(policy.buildRequestHeaders("bad.exe", 10))
        assertNull(policy.buildRequestHeaders("pic.jpg", -1))
    }
}
