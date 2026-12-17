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

class CompanionPermissionMatrixLegacyCoverageTest {

    private val matrix = CompanionPermissionMatrix()

    @Test
    fun newDevicesReceiveOnlyReadCapability() {
        assertEquals(
            setOf(CompanionPermissionMatrix.Capability.READ_SYNC),
            matrix.capabilities(DeviceTrustLevels.Level.NEW)
        )
        assertFalse(matrix.can(DeviceTrustLevels.Level.NEW, CompanionPermissionMatrix.Capability.UPLOAD_ATTACHMENT))
    }

    @Test
    fun repairedDevicesCanUploadButCannotDelete() {
        assertTrue(matrix.can(DeviceTrustLevels.Level.REPAIRED, CompanionPermissionMatrix.Capability.UPLOAD_ATTACHMENT))
        assertFalse(matrix.can(DeviceTrustLevels.Level.REPAIRED, CompanionPermissionMatrix.Capability.DELETE_LOCAL))
    }

    @Test
    fun trustedDevicesCanDeleteButCannotManageDevices() {
        assertTrue(matrix.can(DeviceTrustLevels.Level.TRUSTED, CompanionPermissionMatrix.Capability.DELETE_LOCAL))
        assertFalse(matrix.canManage(DeviceTrustLevels.Level.TRUSTED))
    }

    @Test
    fun blockedDevicesHaveNoCapabilities() {
        assertTrue(matrix.capabilities(DeviceTrustLevels.Level.BLOCKED).isEmpty())
    }
}
