package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class OfflineBannerPolicyTest {

    private val p = OfflineBannerPolicy(confirmAfterMs = 10_000, hideAfterMs = 5_000)

    @Test
    fun upNetworkNoBanner() {
        assertEquals(OfflineBannerPolicy.Banner.NONE, p.update(true, 0))
        assertEquals("", p.text(OfflineBannerPolicy.Banner.NONE))
    }

    @Test
    fun downShowsConnectingThenOffline() {
        assertEquals(OfflineBannerPolicy.Banner.CONNECTING, p.update(false, 0))
        assertEquals(OfflineBannerPolicy.Banner.CONNECTING, p.update(false, 5_000)) // هستيريسس
        assertEquals(OfflineBannerPolicy.Banner.OFFLINE, p.update(false, 10_000))
        assertTrue(p.text(OfflineBannerPolicy.Banner.OFFLINE).contains("سيكمل"))
    }

    @Test
    fun quickFlickerNoFlash() {
        p.update(false, 0)
        assertEquals(OfflineBannerPolicy.Banner.CONNECTING, p.update(true, 2_000))
        // اهتزاز سريع لا يخفي اللافتة قبل hideAfterMs.
        p.update(false, 3_000)
        assertEquals(OfflineBannerPolicy.Banner.CONNECTING, p.update(true, 4_000))
    }

    @Test
    fun stableUpHides() {
        p.update(false, 0)
        p.update(false, 10_000) // OFFLINE
        assertEquals(OfflineBannerPolicy.Banner.NONE, p.update(true, 16_000))
    }
}

class ConnectionQualityBadgeTest {

    private val b = ConnectionQualityBadge()

    @Test
    fun unreachableRed() {
        val x = b.compute(null, 0, false)
        assertEquals(ConnectionQualityBadge.Level.RED, x.level)
        assertEquals("غير متصل", x.label)
    }

    @Test
    fun failuresOrange() {
        val x = b.compute(100L, 3, true)
        assertEquals(ConnectionQualityBadge.Level.ORANGE, x.level)
        assertTrue(x.detail.contains("3"))
    }

    @Test
    fun noDataGray() {
        assertEquals(ConnectionQualityBadge.Level.GRAY, b.compute(null, 0, true).level)
    }

    @Test
    fun latencyTiers() {
        assertEquals(ConnectionQualityBadge.Level.GREEN, b.compute(100L, 0, true).level)
        assertEquals(ConnectionQualityBadge.Level.YELLOW, b.compute(300L, 0, true).level)
        assertEquals(ConnectionQualityBadge.Level.ORANGE, b.compute(900L, 0, true).level)
    }

    @Test
    fun labelsArabic() {
        assertTrue(b.compute(100L, 0, true).label.contains("ممتاز"))
        assertTrue(b.compute(900L, 0, true).label.contains("بطيء"))
    }
}

class SyncProgressCalculatorTest {

    private val c = SyncProgressCalculator()

    @Test
    fun emptyQueue() {
        val p = c.compute(0, 0, "upload")
        assertEquals(0, p.percent)
        assertEquals("لا شيء للمزامنة", p.label)
    }

    @Test
    fun startMidEnd() {
        assertEquals("بدأت المزامنة…", c.compute(0, 10, "x").label)
        assertEquals("جارٍ 5 من 10 (50%)", c.compute(5, 10, "x").label)
        assertEquals("اكتملت المزامنة", c.compute(10, 10, "x").label)
        assertEquals(100, c.compute(10, 10, "x").percent)
    }

    @Test
    fun safeAgainstBadTotals() {
        assertEquals(100, c.compute(15, 10, "x").percent)
        assertEquals(0, c.compute(-5, 10, "x").percent)
        assertEquals(0, c.compute(0, -1, "x").percent) // safeTotal=1
    }

    @Test
    fun fromQueueIncludesFailed() {
        val p = c.fromQueue(pending = 3, failed = 2, done = 5)
        assertEquals(5, p.percent)
        assertTrue(p.phase.contains("بفشل 2"))
    }

    @Test
    fun phaseLabelsArabic() {
        assertEquals("رفع المرفقات", c.phaseLabel("upload"))
        assertEquals("سحب الرسائل والإشعارات", c.phaseLabel("poll"))
        assertEquals("تصريف السجلات", c.phaseLabel("flush"))
        assertEquals("تحضير", c.phaseLabel("other"))
    }
}
