package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DeviceTokenModelTest {

    @Test
    fun issueAndAuthenticate() {
        val m = DeviceTokenModel()
        val t = m.issue("dev1", 1000)!!
        assertTrue(m.authenticate(t.secret, "dev1", 2000))
        assertFalse(m.authenticate(t.secret, "dev2", 2000))
        assertFalse(m.authenticate("bad", "dev1", 2000))
    }

    @Test
    fun expiry() {
        val m = DeviceTokenModel()
        val t = m.issue("dev1", 0, ttlMs = 1000)!!
        assertTrue(m.authenticate(t.secret, "dev1", 999))
        assertFalse(m.authenticate(t.secret, "dev1", 1000))
        assertEquals(1, m.expiredCount(2000))
    }

    @Test
    fun reissueRevokesPrevious() {
        val m = DeviceTokenModel()
        val t1 = m.issue("dev1", 0)!!
        val t2 = m.issue("dev1", 1000)!!
        assertFalse(m.authenticate(t1.secret, "dev1", 2000))
        assertTrue(m.authenticate(t2.secret, "dev1", 2000))
        assertEquals(1, m.size())
    }

    @Test
    fun revokeTokenAndDevice() {
        val m = DeviceTokenModel()
        val t = m.issue("dev1", 0)!!
        assertTrue(m.revoke(t.secret))
        assertFalse(m.authenticate(t.secret, "dev1", 1))
        assertFalse(m.revoke(t.secret))
    }

    @Test
    fun revokeAllForDevice() {
        val m = DeviceTokenModel()
        m.issue("dev1", 0)
        m.issue("dev1", 1000) // يستبدل
        m.issue("dev2", 2000)
        assertEquals(1, m.revokeDevice("dev1"))
        assertEquals(1, m.size())
    }

    @Test
    fun invalidIssue() {
        val m = DeviceTokenModel()
        assertNull(m.issue("", 0))
        assertNull(m.issue("dev", 0, ttlMs = 0))
    }
}
