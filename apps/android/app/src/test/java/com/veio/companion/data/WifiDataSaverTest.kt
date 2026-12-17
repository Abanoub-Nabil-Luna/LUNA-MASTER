package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class WifiOnlySyncGateTest {

    @Test
    fun wifiAlwaysAllowed() {
        val g = WifiOnlySyncGate()
        assertTrue(g.allow(WifiOnlySyncGate.Network.WIFI, 5_000_000))
        assertTrue(g.allow(WifiOnlySyncGate.Network.WIFI, 10))
    }

    @Test
    fun cellularSmallOnly() {
        val g = WifiOnlySyncGate()
        assertTrue(g.allow(WifiOnlySyncGate.Network.CELLULAR, 32_000))
        assertFalse(g.allow(WifiOnlySyncGate.Network.CELLULAR, 128_000))
        assertTrue(g.rejectReason(WifiOnlySyncGate.Network.CELLULAR, 128_000)
            ?.contains("واي فاي") == true)
    }

    @Test
    fun noneNeverAndToggle() {
        val g = WifiOnlySyncGate()
        assertFalse(g.allow(WifiOnlySyncGate.Network.NONE, 10))
        assertFalse(g.allow(WifiOnlySyncGate.Network.NONE, 0))
        assertEquals("لا اتصال: أعد المحاولة عند توفر الشبكة",
            g.rejectReason(WifiOnlySyncGate.Network.NONE, 10))
        assertNull(g.rejectReason(WifiOnlySyncGate.Network.WIFI, 10))
        g.enforceWifiOnly = false
        assertTrue(g.allow(WifiOnlySyncGate.Network.CELLULAR, 5_000_000))
    }

    @Test
    fun limitChange() {
        val g = WifiOnlySyncGate()
        assertTrue(g.setSmallOpLimit(128 * 1024L))
        assertEquals(128 * 1024L, g.smallOpLimit())
        assertTrue(g.allow(WifiOnlySyncGate.Network.CELLULAR, 100_000))
        assertFalse(g.setSmallOpLimit(512))
        assertEquals(128 * 1024L, g.smallOpLimit()) // لم يتغير
    }
}

class DataSaverModelTest {

    @Test
    fun manualTrigger() {
        val d = DataSaverModel()
        d.trigger = DataSaverModel.Trigger.MANUAL
        assertFalse(d.active(WifiOnlySyncGate.Network.WIFI))
        d.setManual(true)
        assertTrue(d.active(WifiOnlySyncGate.Network.WIFI))
        assertEquals("توفير البيانات: مفعل", d.statusText(WifiOnlySyncGate.Network.WIFI))
        d.setManual(false)
        assertEquals("توفير البيانات: متوقف", d.statusText(WifiOnlySyncGate.Network.WIFI))
    }

    @Test
    fun cellularTrigger() {
        val d = DataSaverModel()
        d.trigger = DataSaverModel.Trigger.ON_CELLULAR
        assertTrue(d.active(WifiOnlySyncGate.Network.CELLULAR))
        assertFalse(d.active(WifiOnlySyncGate.Network.WIFI))
        assertEquals(2, d.thumbnailQuality(WifiOnlySyncGate.Network.CELLULAR))
        assertEquals(0, d.thumbnailQuality(WifiOnlySyncGate.Network.WIFI))
    }

    @Test
    fun deferLargeDownloads() {
        val d = DataSaverModel()
        d.trigger = DataSaverModel.Trigger.ON_CELLULAR
        assertTrue(d.deferDownload(WifiOnlySyncGate.Network.CELLULAR, 5 * 1024 * 1024L))
        assertFalse(d.deferDownload(WifiOnlySyncGate.Network.CELLULAR, 1024))
        assertFalse(d.deferDownload(WifiOnlySyncGate.Network.WIFI, 5 * 1024 * 1024L))
        d.trigger = DataSaverModel.Trigger.NEVER
        assertFalse(d.deferDownload(WifiOnlySyncGate.Network.CELLULAR, 5 * 1024 * 1024L))
    }
}
