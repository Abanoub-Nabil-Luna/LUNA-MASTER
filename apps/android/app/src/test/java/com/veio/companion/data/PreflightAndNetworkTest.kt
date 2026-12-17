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

class NetworkTypePolicyIntegrationTest {

    private val policy = NetworkTypePolicy()

    @Test
    fun offlineBlocksAllNetworkOperations() {
        assertFalse(policy.canUpload(NetworkTypePolicy.Net.NONE, 1))
        assertFalse(policy.canSync(NetworkTypePolicy.Net.NONE))
        assertFalse(policy.canPreview(NetworkTypePolicy.Net.NONE, 1))
    }

    @Test
    fun wifiAllowsLargeUploadAndPreview() {
        assertTrue(policy.canUpload(NetworkTypePolicy.Net.WIFI, 50L * 1024 * 1024))
        assertTrue(policy.canSync(NetworkTypePolicy.Net.WIFI))
        assertTrue(policy.canPreview(NetworkTypePolicy.Net.WIFI, 50L * 1024 * 1024))
    }

    @Test
    fun meteredWifiUsesConfiguredThreshold() {
        assertTrue(policy.canUpload(NetworkTypePolicy.Net.METERED_WIFI, 4L * 1024 * 1024))
        assertFalse(policy.canUpload(NetworkTypePolicy.Net.METERED_WIFI, 6L * 1024 * 1024))
        assertTrue(policy.configure(cellularLarge = false, thresholdBytes = 2L * 1024 * 1024))
        assertFalse(policy.canUpload(NetworkTypePolicy.Net.METERED_WIFI, 3L * 1024 * 1024))
    }

    @Test
    fun cellularRequiresExplicitOptIn() {
        assertFalse(policy.canUpload(NetworkTypePolicy.Net.CELLULAR, 1000))
        assertTrue(policy.configure(cellularLarge = true, thresholdBytes = 2L * 1024 * 1024))
        assertTrue(policy.canUpload(NetworkTypePolicy.Net.CELLULAR, 1L * 1024 * 1024))
        assertFalse(policy.canUpload(NetworkTypePolicy.Net.CELLULAR, 3L * 1024 * 1024))
    }
}
