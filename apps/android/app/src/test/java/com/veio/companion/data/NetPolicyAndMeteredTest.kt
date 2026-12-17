package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NetworkTypePolicyBasicTest {

    private val p = NetworkTypePolicy()

    @Test
    fun wifiAlwaysAllowed() {
        assertTrue(p.canUpload(NetworkTypePolicy.Net.WIFI, Long.MAX_VALUE / 2))
        assertTrue(p.canSync(NetworkTypePolicy.Net.WIFI))
    }

    @Test
    fun noneBlocksEverything() {
        assertFalse(p.canUpload(NetworkTypePolicy.Net.NONE, 1))
        assertFalse(p.canSync(NetworkTypePolicy.Net.NONE))
        assertFalse(p.canPreview(NetworkTypePolicy.Net.NONE, 1))
    }

    @Test
    fun cellularDefaultBlockedForLarge() {
        assertFalse(p.canUpload(NetworkTypePolicy.Net.CELLULAR, 6L * 1024 * 1024))
        p.configure(cellularLarge = true, thresholdBytes = 8L * 1024 * 1024)
        assertTrue(p.canUpload(NetworkTypePolicy.Net.CELLULAR, 6L * 1024 * 1024))
        assertFalse(p.canUpload(NetworkTypePolicy.Net.CELLULAR, 9L * 1024 * 1024))
    }

    @Test
    fun meteredWifiThreshold() {
        assertTrue(p.canUpload(NetworkTypePolicy.Net.METERED_WIFI, 4L * 1024 * 1024))
        assertFalse(p.canUpload(NetworkTypePolicy.Net.METERED_WIFI, 6L * 1024 * 1024))
    }

    @Test
    fun previewLimits() {
        assertTrue(p.canPreview(NetworkTypePolicy.Net.WIFI, 100L * 1024 * 1024))
        assertFalse(p.canPreview(NetworkTypePolicy.Net.CELLULAR, 3L * 1024 * 1024))
        assertTrue(p.canPreview(NetworkTypePolicy.Net.CELLULAR, 1024))
    }

    @Test
    fun describe() {
        assertEquals("واي فاي", p.describe(NetworkTypePolicy.Net.WIFI))
        assertEquals("بلا اتصال", p.describe(NetworkTypePolicy.Net.NONE))
    }

    @Test
    fun badConfigureRejected() {
        assertFalse(p.configure(true, 0))
        assertFalse(p.configure(true, -5))
    }
}

class MeteredPolicyModelTest {

    @Test
    fun accumulationAndRoll() {
        val m = MeteredPolicyModel(monthlyCapBytes = 1000)
        m.recordUpload("2026-02", 300)
        m.recordDownload("2026-02", 200)
        assertEquals(500, m.usedBytes())
        assertEquals(50, m.usedPercent())
        assertEquals("ok", m.status())
        // شهر جديد: تصفير
        m.recordUpload("2026-03", 100)
        assertEquals(100, m.usedBytes())
    }

    @Test
    fun warnThenCap() {
        val m = MeteredPolicyModel(monthlyCapBytes = 1000)
        m.setWarnPercent(80)
        m.recordUpload("m", 850)
        assertEquals("warn", m.status())
        m.recordDownload("m", 200)
        assertEquals("capped", m.status())
        assertFalse(m.canUploadCellular())
        assertEquals(0, m.remainingBytes())
    }

    @Test
    fun negativeRejected() {
        val m = MeteredPolicyModel()
        assertFalse(m.recordUpload("m", -1))
        assertFalse(m.recordDownload("m", -1))
        assertFalse(m.setWarnPercent(5))
        assertFalse(m.setWarnPercent(100))
    }

    @Test
    fun warnPercentRange() {
        val m = MeteredPolicyModel()
        assertTrue(m.setWarnPercent(10))
        assertTrue(m.setWarnPercent(99))
    }
}
