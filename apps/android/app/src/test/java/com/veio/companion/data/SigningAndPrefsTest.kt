package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات سياسة التوقيع وتفضيلات الإشعارات (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*SignedRequestPolicy*" --tests "*NotificationPreferences*"
 */
class SigningAndPrefsTest {

    private class FakeClock {
        var now: Long = 7_777_000L
    }

    private fun policy(clock: FakeClock, nonce: String = "abc123def456abc123def456abc12345"): SignedRequestPolicy {
        return SignedRequestPolicy(clock = { clock.now }, nonceSource = { nonce })
    }

    private fun profile(signing: Boolean = true) = ConnectionProfile.loopback().let {
        ConnectionProfile(it.name, it.host, it.port, it.environment, requireSigning = signing)
    }

    // ---------- SignedRequestPolicy ----------

    @Test
    fun canonicalTextMatchesServerContract() {
        val clock = FakeClock()
        val p = policy(clock)
        val result = p.precheck(SignedRequestPolicy.Request("POST", "/v1/voice", 1000, profile()))
        val spec = (result as SignedRequestPolicy.Precheck.Sign).spec
        val parts = spec.canonicalText.split("\n")
        assertEquals(5, parts.size)
        assertEquals("POST", parts[0])
        assertEquals("/v1/voice", parts[1])
        assertEquals("7777000", parts[2])
        assertEquals("abc123def456abc123def456abc12345", parts[3])
        assertEquals("0", parts[4])
    }

    @Test
    fun unknownRouteRejected() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("GET", "/v1/hack", 0, profile()))
        assertEquals("نقطة نهاية غير معروفة", (r as SignedRequestPolicy.Precheck.Reject).reason)
    }

    @Test
    fun nonV1RouteRejected() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("GET", "/admin", 0, profile()))
        assertTrue((r as SignedRequestPolicy.Precheck.Reject).reason.contains("نطاق"))
    }

    @Test
    fun badMethodRejected() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("DELETE", "/v1/notify", 0, profile()))
        assertEquals("طريقة غير مدعومة", (r as SignedRequestPolicy.Precheck.Reject).reason)
    }

    @Test
    fun bodyOverEndpointLimitRejected() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("POST", "/v1/voice", 7L * 1024 * 1024, profile()))
        assertTrue((r as SignedRequestPolicy.Precheck.Reject).reason.contains("حد النقطة"))
    }

    @Test
    fun bodyOnGetRejected() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("GET", "/v1/notifications", 10, profile()))
        assertEquals("نقطة بلا جسم", (r as SignedRequestPolicy.Precheck.Reject).reason)
    }

    @Test
    fun getWithoutBodySigns() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("GET", "/v1/notifications", 0, profile()))
        assertTrue(r is SignedRequestPolicy.Precheck.Sign)
    }

    @Test
    fun headerNamesComplete() {
        val p = policy(FakeClock())
        val names = p.headerNames()
        assertEquals(5, names.size)
        assertTrue(names.all { it.startsWith("X-VEIO-") })
    }

    @Test
    fun signingRequiredMirrorsProfile() {
        val p = policy(FakeClock())
        assertTrue(p.signingRequired(profile(signing = true)))
        assertTrue(!p.signingRequired(profile(signing = false)))
    }

    @Test
    fun methodCaseNormalized() {
        val p = policy(FakeClock())
        val r = p.precheck(SignedRequestPolicy.Request("post", "/v1/voice", 100, profile()))
        assertEquals("POST", (r as SignedRequestPolicy.Precheck.Sign).spec.method)
    }

    // ---------- NotificationPreferences ----------

    @Test
    fun defaultsMatchExpectedSources() {
        val prefs = NotificationPreferences.defaults()
        assertTrue(prefs.allowed(NotificationPreferences.SOURCE_STUDY))
        assertTrue(prefs.allowed(NotificationPreferences.SOURCE_CALENDAR))
        assertTrue(!prefs.allowed(NotificationPreferences.SOURCE_MEMORY))
        assertTrue(!prefs.allowed(NotificationPreferences.SOURCE_SYSTEM))
        assertEquals(2, prefs.enabledCount())
    }

    @Test
    fun unknownSourceRejected() {
        var threw = false
        try { NotificationPreferences.defaults().allowed("spam") } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
        threw = false
        try { NotificationPreferences.defaults().withSource("spam", true) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun togglePersistsInCopy() {
        val prefs = NotificationPreferences.defaults().withSource(NotificationPreferences.SOURCE_MEMORY, true)
        assertTrue(prefs.allowed(NotificationPreferences.SOURCE_MEMORY))
        // الافتراضي غير متأثر (ثبات).
        assertTrue(!NotificationPreferences.defaults().allowed(NotificationPreferences.SOURCE_MEMORY))
    }

    @Test
    fun allOffClearsEverything() {
        val prefs = NotificationPreferences.defaults().allOff()
        assertEquals(0, prefs.enabledCount())
        for (source in NotificationPreferences.SOURCES) {
            assertTrue(!prefs.allowed(source))
        }
    }

    @Test
    fun resetReturnsToDefaults() {
        val prefs = NotificationPreferences.defaults().allOff().withSource(NotificationPreferences.SOURCE_SYSTEM, true)
        val back = prefs.reset()
        assertEquals(NotificationPreferences.defaults(), back)
    }

    @Test
    fun mapRoundTripTolerant() {
        val prefs = NotificationPreferences.defaults().withSource(NotificationPreferences.SOURCE_SYSTEM, true)
        val restored = NotificationPreferences.fromMap(prefs.toMap())
        assertEquals(prefs, restored)
        val garbage = NotificationPreferences.fromMap(mapOf("study" to "yes", "unknown" to true))
        assertEquals(NotificationPreferences.defaults(), garbage)
    }

    @Test
    fun fromMapKeepsKnownSourcesOnly() {
        val prefs = NotificationPreferences.fromMap(
            mapOf(
                NotificationPreferences.SOURCE_MEMORY to true,
                NotificationPreferences.SOURCE_STUDY to false,
                "extra" to true
            )
        )
        assertTrue(prefs.allowed(NotificationPreferences.SOURCE_MEMORY))
        assertTrue(!prefs.allowed(NotificationPreferences.SOURCE_STUDY))
        assertTrue(!prefs.allowed(NotificationPreferences.SOURCE_SYSTEM)) // افتراضي
        assertTrue(prefs.allowed(NotificationPreferences.SOURCE_CALENDAR)) // افتراضي
    }
}
