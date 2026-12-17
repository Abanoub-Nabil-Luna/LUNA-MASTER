package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات كتالوج النهايات وملفات الاتصال (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*LocalEndpointCatalog*" --tests "*ConnectionProfile*"
 */
class LocalEndpointCatalogTest {

    private val catalog = LocalEndpointCatalog()

    @Test
    fun knownEndpointsResolve() {
        assertEquals("chat", catalog.require("/v1/notify", "POST").requiredScope)
        assertEquals("voice:send", catalog.require("/v1/voice", "POST").requiredScope)
        assertEquals("notifications:read", catalog.require("/v1/notifications", "GET").requiredScope)
        assertEquals("study:sync", catalog.require("/v1/study/sync", "GET").requiredScope)
        assertNull(catalog.require("/v1/pc/status", "GET").requiredScope)
    }

    @Test
    fun methodMatchingIsCaseInsensitive() {
        assertEquals("chat", catalog.require("/v1/notify", "post").requiredScope)
        assertEquals("chat", catalog.find("/V1/NOTIFY".lowercase(), "POST")?.requiredScope)
    }

    @Test
    fun unknownRouteRejected() {
        assertNull(catalog.find("/v1/admin", "GET"))
        var threw = false
        try { catalog.require("/v1/admin", "GET") } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun voiceBodyLimitMatchesServer() {
        val voice = catalog.require("/v1/voice", "POST")
        assertEquals(6L * 1024 * 1024, voice.maxBodyBytes)
        assertTrue(catalog.bodyAllowed("/v1/voice", "POST", 5L * 1024 * 1024))
        assertFalse(catalog.bodyAllowed("/v1/voice", "POST", 7L * 1024 * 1024))
    }

    @Test
    fun getEndpointsTakeNoBody() {
        assertFalse(catalog.bodyAllowed("/v1/notifications", "GET", 1))
        assertTrue(catalog.bodyAllowed("/v1/notifications", "GET", 0))
    }

    @Test
    fun unknownRouteFailsBodyCheck() {
        assertFalse(catalog.bodyAllowed("/v1/unknown", "POST", 10))
    }

    @Test
    fun negativeBodyRejected() {
        assertFalse(catalog.bodyAllowed("/v1/notify", "POST", -1))
    }

    @Test
    fun syncPostHasOwnLimit() {
        assertEquals(24L * 1024 * 1024, catalog.require("/v1/study/sync", "POST").maxBodyBytes)
        assertTrue(catalog.bodyAllowed("/v1/study/sync", "POST", 20L * 1024 * 1024))
    }

    @Test
    fun availableForFiltersByScopes() {
        val minimal = catalog.availableFor(setOf("chat", "history", "memory:read", "memory:write"))
        // الإشعارات والصوت والمزامنة خارج الافتراضي.
        assertTrue(minimal.none { it.requiredScope == "notifications:read" })
        assertTrue(minimal.none { it.requiredScope == "voice:send" })
        assertTrue(minimal.any { it.route == "/v1/notify" })
        val withVoice = catalog.availableFor(setOf("chat", "voice:send"))
        assertTrue(withVoice.any { it.route == "/v1/voice" })
    }

    @Test
    fun catalogSizeStable() {
        assertEquals(8, catalog.size())
    }
}

class ConnectionProfileTest {

    @Test
    fun loopbackProfileBasics() {
        val p = ConnectionProfile.loopback()
        assertEquals("http://127.0.0.1:8765", p.baseUrl())
        assertEquals(ConnectionProfile.Environment.LOOPBACK, p.environment)
        assertTrue(p.backgroundSyncAllowed())
    }

    @Test
    fun hostsAcceptPrivateRanges() {
        for (host in listOf("localhost", "127.0.0.1", "192.168.1.5", "10.0.0.2", "172.16.0.1", "100.101.102.103", "mybox.ts.net", "app.localhost")) {
            assertTrue("يجب قبول " + host, ConnectionProfile.isAllowedHost(host))
        }
    }

    @Test
    fun hostsRejectPublicAndGarbage() {
        for (host in listOf("", "8.8.8.8", "example.com", "172.32.0.1", "100.50.0.1", "11.0.0.1", "999.1.1.1", "1.2.3")) {
            assertFalse("يجب رفض " + host, ConnectionProfile.isAllowedHost(host))
        }
    }

    @Test
    fun tailscaleRangeBounds() {
        assertTrue(ConnectionProfile.isAllowedHost("100.64.0.1"))
        assertTrue(ConnectionProfile.isAllowedHost("100.127.255.254"))
        assertFalse(ConnectionProfile.isAllowedHost("100.63.255.254"))
        assertFalse(ConnectionProfile.isAllowedHost("100.128.0.1"))
    }

    @Test
    fun hostCaseAndWhitespaceNormalized() {
        assertTrue(ConnectionProfile.isAllowedHost("  LOCALHOST  "))
        assertTrue(ConnectionProfile.isAllowedHost("MyBox.TS.NET"))
    }

    @Test
    fun invalidPortRejected() {
        for (port in listOf(0, -1, 65536)) {
            var threw = false
            try { ConnectionProfile("x", "127.0.0.1", port, ConnectionProfile.Environment.LOOPBACK) }
            catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض منفذ " + port, threw)
        }
    }

    @Test
    fun publicHostProfileRejectedAtConstruction() {
        var threw = false
        try { ConnectionProfile("عام", "8.8.8.8", 8765, ConnectionProfile.Environment.LOCAL_LAN) }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue("عنوان عام يجب أن يُرفض فور البناء", threw)
    }

    @Test
    fun blankNameRejected() {
        var threw = false
        try { ConnectionProfile("  ", "127.0.0.1", 8765, ConnectionProfile.Environment.LOOPBACK) }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun longNameRejected() {
        var threw = false
        try { ConnectionProfile("ن".repeat(41), "127.0.0.1", 8765, ConnectionProfile.Environment.LOOPBACK) }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun tailscaleFactoryBuildsCorrectEnvironment() {
        val p = ConnectionProfile.tailscale("mybox.ts.net", 9000)
        assertEquals(ConnectionProfile.Environment.TAILSCALE, p.environment)
        assertEquals(9000, p.port)
        assertEquals("Tailscale → http://mybox.ts.net:9000 (TAILSCALE)", p.describe())
    }

    @Test
    fun signingOptionalOnlyInTestProfiles() {
        val unsigned = ConnectionProfile("اختبار", "127.0.0.1", 8765, ConnectionProfile.Environment.LOOPBACK, requireSigning = false)
        assertFalse(unsigned.backgroundSyncAllowed())
        assertEquals("اختبار → http://127.0.0.1:8765 (LOOPBACK)", unsigned.describe())
    }
}
