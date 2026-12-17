package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class NetworkProfileSwitcherTest {

    private val s = NetworkProfileSwitcher()

    private fun home() = NetworkProfileSwitcher.Profile(
        "المنزل", "HomeNet-5G", "192.168.1.50", 1
    )

    @Test
    fun addValidProfile() {
        assertTrue(s.add(home()))
        assertEquals(listOf("المنزل"), s.known())
        assertNull(s.active())
    }

    @Test
    fun addRejectsInvalid() {
        assertFalse(s.add(NetworkProfileSwitcher.Profile("", "x", "y", 1)))
        assertFalse(s.add(NetworkProfileSwitcher.Profile("أ", "", "y", 1)))
        assertFalse(s.add(NetworkProfileSwitcher.Profile("أ", "x", "", 1)))
        assertFalse(s.add(NetworkProfileSwitcher.Profile("أ", "x", "y", 3)))
        assertTrue(s.known().isEmpty())
    }

    @Test
    fun unknownNetworkNoAutoConnect() {
        val d = s.onNetworkSeen("CoffeeShop_Free", wasConnected = false)
        assertFalse(d.reconnect)
        assertTrue(d.reason.contains("غير معروفة"))
    }

    @Test
    fun untrustedNetworkManualOnly() {
        s.add(NetworkProfileSwitcher.Profile("مقهى", "Cafe", "10.0.0.9", 0))
        val d = s.onNetworkSeen("Cafe", wasConnected = false)
        assertFalse(d.reconnect)
        assertTrue(d.reason.contains("يدوي"))
    }

    @Test
    fun trustedNetworkReconnects() {
        s.add(home())
        val d = s.onNetworkSeen("HomeNet-5G", wasConnected = false)
        assertTrue(d.reconnect)
        assertEquals("المنزل", s.active()!!.name)
        assertTrue(d.reason.contains("192.168.1.50"))
    }

    @Test
    fun sameNetworkNoChange() {
        s.add(home())
        s.onNetworkSeen("HomeNet-5G", wasConnected = false)
        val d = s.onNetworkSeen("HomeNet-5G", wasConnected = true)
        assertFalse(d.reconnect)
        assertTrue(d.reason.contains("لا تغيير"))
    }

    @Test
    fun lostFallsBackToTrusted() {
        s.add(NetworkProfileSwitcher.Profile("مكتب", "Office", "10.1.1.5", 1))
        s.add(NetworkProfileSwitcher.Profile("VPN", "Tailscale", "100.64.0.2", 2))
        s.onNetworkSeen("Office", wasConnected = false)
        val d = s.onLost()
        assertTrue(d.reconnect)
        assertEquals("VPN", s.active()!!.name)
    }

    @Test
    fun lostWithoutAlternativeWaits() {
        s.add(home())
        s.onNetworkSeen("HomeNet-5G", wasConnected = false)
        val d = s.onLost()
        assertFalse(d.reconnect)
        assertTrue(d.reason.contains("انتظر"))
        assertNull(s.active())
    }

    @Test
    fun removeDeactivates() {
        s.add(home())
        s.onNetworkSeen("HomeNet-5G", wasConnected = false)
        s.remove("المنزل")
        assertNull(s.active())
        assertTrue(s.known().isEmpty())
    }
}

class CompanionPermissionMatrixTest {

    private val m = CompanionPermissionMatrix()

    @Test
    fun allKnownFunctions() {
        val names = m.all().map { it.function }
        assertTrue(names.contains("voice_recording"))
        assertTrue(names.contains("notifications_post"))
        assertTrue(names.contains("media_pick"))
        assertTrue(names.contains("background_sync"))
    }

    @Test
    fun voiceRecordingBlockedWithoutPermission() {
        val v = m.judge("voice_recording", permissionGranted = false)
        assertFalse(v.usable)
        assertTrue(v.note.contains("معطل"))
    }

    @Test
    fun voiceRecordingUsableWithPermission() {
        val v = m.judge("voice_recording", permissionGranted = true)
        assertTrue(v.usable)
    }

    @Test
    fun notificationsDegradedNotBlocked() {
        val v = m.judge("notifications_post", permissionGranted = false)
        assertTrue(v.usable)
        assertTrue(v.note.contains("داخل الشاشة"))
    }

    @Test
    fun unknownFunctionRejected() {
        val v = m.judge("hack", permissionGranted = true)
        assertFalse(v.usable)
        assertTrue(v.note.contains("غير معروفة"))
    }

    @Test
    fun permissionMayServeMultipleFunctions() {
        // كل إذن في المصفوفة مرتبط بوظيفة واحدة على الأقل.
        for (req in m.all()) {
            assertTrue(m.forPermission(req.permission).isNotEmpty())
        }
    }

    @Test
    fun missingSummaryArabicAndOrdered() {
        val s = m.missingSummary(emptySet())
        assertEquals(4, s.size)
        // كل سطر يشرح الأثر — لا فراغات.
        assertTrue(s.all { it.isNotBlank() })
    }

    @Test
    fun grantedEverythingEmptySummary() {
        val granted = m.all().map { it.permission }.toSet()
        assertTrue(m.missingSummary(granted).isEmpty())
    }

    @Test
    fun minimalUsableTrue() {
        assertTrue(m.minimalUsableWithoutPermissions())
    }
}
