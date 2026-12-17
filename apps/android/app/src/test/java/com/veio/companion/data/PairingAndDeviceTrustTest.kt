package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PairingCodeModelTest {

    @Test
    fun issueAndVerify() {
        val p = PairingCodeModel()
        assertFalse(p.issue("12345", 0))    // 5 خانات
        assertFalse(p.issue("12345a", 0))   // غير رقمي
        assertTrue(p.issue("123456", 1000))
        assertTrue(p.verify("123456", 2000, "dev1"))
        assertEquals("dev1", p.pairedDeviceId)
    }

    @Test
    fun expiryAndAttempts() {
        val p = PairingCodeModel(60_000)
        p.issue("654321", 0)
        assertFalse(p.isExpired(59_999))
        assertTrue(p.isExpired(60_001))
        assertFalse(p.verify("654321", 60_001, "dev")) // منتهي
        p.issue("654321", 0)
        repeat(5) { p.verify("000000", 100, "dev") }   // 5 محاولات خاطئة
        assertEquals(0, p.attemptsLeft())
        assertFalse(p.verify("654321", 100, "dev"))    // حُجب
    }

    @Test
    fun constantTimeComparePath() {
        val p = PairingCodeModel()
        p.issue("111111", 0)
        assertFalse(p.verify("111112", 10, "d")) // آخر حرف مختلف
        assertFalse(p.verify("1111112", 10, "d")) // طول مختلف
        assertNull(p.pairedDeviceId)
        p.revoke()
        assertFalse(p.verify("111111", 10, "d")) // ملغى أصلًا
    }
}

class DeviceTrustRegistryTest {

    private val fp1 = "a".repeat(64)
    private val fp2 = "b".repeat(64)

    @Test
    fun registerRules() {
        val t = DeviceTrustModel()
        assertTrue(t.register("d1", fp1, 100))
        assertFalse(t.register("d1", fp2, 101))   // معرف مكرر
        assertFalse(t.register("d2", "xyz", 102)) // بصمة قصيرة
        assertFalse(t.register("d3", fp1.uppercase(), 103)) // بصمة مكررة
        assertFalse(t.register("d4", "g".repeat(64), 104))  // غير سداسية
        assertTrue(t.register("d2", fp2, 105))
        assertEquals(2, t.trustedCount())
        assertEquals("d1", t.activeDeviceId) // أول مسجل يصبح نشطًا
    }

    @Test
    fun activeSwitchAndRevoke() {
        val t = DeviceTrustModel()
        t.register("d1", fp1, 100)
        t.register("d2", fp2, 101)
        assertTrue(t.switchActive("d2"))
        assertTrue(t.isActive("d2"))
        assertFalse(t.switchActive("ghost"))
        assertTrue(t.revoke("d2"))
        assertFalse(t.isTrusted("d2"))
        assertEquals("d1", t.activeDeviceId) // انتقل لأول موثوق
        assertFalse(t.revoke("ghost"))
    }
}
