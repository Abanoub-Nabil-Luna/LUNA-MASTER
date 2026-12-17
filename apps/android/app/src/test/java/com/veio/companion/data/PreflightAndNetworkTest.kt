package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UploadPreflightCheckerTest {

    private val c = UploadPreflightChecker()

    @Test
    fun blankMimeRejected() {
        val r = c.check("", 100, 0)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("غير معروف"))
    }

    @Test
    fun unknownMimeRejected() {
        val r = c.check("application/x-msdownload", 100, 0)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("غير مدعوم"))
    }

    @Test
    fun emptyFileRejected() {
        val r = c.check("image/jpeg", 0, 0)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("فارغ"))
    }

    @Test
    fun smallImageAcceptedAsIs() {
        val r = c.check("image/jpeg", 500_000, 0)
        assertTrue(r.ok)
        assertFalse(r.requiresCompression)
        assertTrue(r.reason.contains("كما هي"))
    }

    @Test
    fun largeImageFlagsCompression() {
        val r = c.check("image/jpeg", 2_500_000, 0)
        assertTrue(r.ok)
        assertTrue(r.requiresCompression)
        assertTrue(r.reason.contains("تضغط"))
    }

    @Test
    fun overRawLimitRejected() {
        val r = c.check("image/png", 4_000_000, 0)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("أكبر من الحد"))
    }

    @Test
    fun imageCapPerBatch() {
        val r = c.check("image/jpeg", 100, 4)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("4"))
    }

    @Test
    fun pdfWithinLimitAccepted() {
        val r = c.check("application/pdf", 6_000_000, 0)
        assertTrue(r.ok)
    }

    @Test
    fun pdfOverLimitRejected() {
        val r = c.check("application/pdf", 8_000_000, 0)
        assertFalse(r.ok)
    }

    @Test
    fun voiceWithinB64LimitAccepted() {
        val r = c.check("audio/ogg", 2_000_000, 0)
        assertTrue(r.ok)
        assertTrue(r.reason.contains("ضمن الحد"))
    }

    @Test
    fun voiceOverB64LimitRejected() {
        // raw بحيث b64 > 4MB: raw > 3145728
        val r = c.check("audio/ogg", 3_500_000, 0)
        assertFalse(r.ok)
    }

    @Test
    fun b64SizeFormula() {
        assertEquals(4L, c.b64Size(3))
        assertEquals(8L, c.b64Size(4))
        assertEquals(0L, c.b64Size(0))
        assertEquals(4L, c.b64Size(1))
    }

    @Test
    fun batchEstimateSumsB64() {
        val est = c.batchBodyEstimateBytes(listOf(3L, 3L, 3L))
        assertEquals(12L, est)
    }

    @Test
    fun batchUnderCapPasses() {
        // 4 صور × 3MB = 12MB خام → ~16MB ب64 — تحت 20MB.
        assertFalse(c.batchExceedsServerCap(listOf(3L * 1024 * 1024, 3L * 1024 * 1024, 3L * 1024 * 1024, 3L * 1024 * 1024)))
    }

    @Test
    fun batchOverCapDetected() {
        // 10 ملفات × 7MB = 70MB خام → ~93MB — فوق السقف.
        val items = List(10) { 7L * 1024 * 1024 }
        assertTrue(c.batchExceedsServerCap(items))
    }
}

class NetworkTypePolicyTest {

    private val p = NetworkTypePolicy()

    @Test
    fun noNetworkBlocksEverything() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.NONE, false, 50, 1000)
        assertFalse(d.go)
        val n = p.notificationsDecision(NetworkTypePolicy.Network.NONE)
        assertFalse(n.go)
        val m = p.messagesDecision(NetworkTypePolicy.Network.NONE, 50)
        assertFalse(m.go)
    }

    @Test
    fun wifiFullUpload() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.WIFI, false, 40, 10L * 1024 * 1024)
        assertTrue(d.go)
        assertEquals(NetworkTypePolicy.WIFI_CHUNK, d.maxChunkBytes)
    }

    @Test
    fun meteredSmallChunk() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.METERED, true, 90, 1000)
        assertTrue(d.go)
        assertEquals(NetworkTypePolicy.METERED_CHUNK, d.maxChunkBytes)
    }

    @Test
    fun meteredLowBatteryBlocks() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.METERED, false, 20, 1000)
        assertFalse(d.go)
        assertTrue(d.reason.contains("انتظر"))
    }

    @Test
    fun meteredLargePendingBlocks() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.METERED, false, 80, 5L * 1024 * 1024)
        assertFalse(d.go)
        assertTrue(d.reason.contains("واي فاي"))
    }

    @Test
    fun meteredSmallPendingAllowed() {
        val d = p.uploadsDecision(NetworkTypePolicy.Network.METERED, false, 80, 500_000)
        assertTrue(d.go)
    }

    @Test
    fun notificationsAlwaysLight() {
        val d = p.notificationsDecision(NetworkTypePolicy.Network.METERED)
        assertTrue(d.go)
        assertTrue(d.reason.contains("خفيفة"))
    }

    @Test
    fun messagesCriticalBatteryOnMeteredBlocked() {
        val d = p.messagesDecision(NetworkTypePolicy.Network.METERED, 8)
        assertFalse(d.go)
        assertTrue(d.reason.contains("حرجة"))
    }

    @Test
    fun messagesWifiFullSync() {
        val d = p.messagesDecision(NetworkTypePolicy.Network.WIFI, 8)
        assertTrue(d.go)
        assertEquals(NetworkTypePolicy.WIFI_CHUNK, d.maxChunkBytes)
    }
}
