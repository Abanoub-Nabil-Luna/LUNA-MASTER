package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لتنبيه لقطات الشاشة. */
class ScreenshotNoticeTest {

    @Test
    fun firstEventShowsNotice() {
        val m = ScreenshotNoticeModel()
        assertTrue(m.onScreenshotEvent("c1", 1_000))
        assertEquals("أُلتقطت لقطة شاشة لهذه المحادثة", m.noticeText())
    }

    @Test
    fun duplicateWithinWindowSuppressed() {
        val m = ScreenshotNoticeModel(dedupWindowMillis = 5_000)
        assertTrue(m.onScreenshotEvent("c1", 1_000))
        assertFalse(m.onScreenshotEvent("c1", 3_000))
        assertTrue(m.onScreenshotEvent("c1", 7_000))
    }

    @Test
    fun perConversationDedup() {
        val m = ScreenshotNoticeModel(dedupWindowMillis = 10_000)
        assertTrue(m.onScreenshotEvent("c1", 1_000))
        assertTrue(m.onScreenshotEvent("c2", 1_000))
    }

    @Test
    fun privacyModeBlocksAll() {
        val m = ScreenshotNoticeModel()
        m.setPrivacyMode(true)
        assertTrue(m.isPrivacyMode())
        assertFalse(m.onScreenshotEvent("c1", 1_000))
        m.setPrivacyMode(false)
        assertTrue(m.onScreenshotEvent("c1", 2_000))
    }

    @Test
    fun resetClearsDedup() {
        val m = ScreenshotNoticeModel(dedupWindowMillis = 100_000)
        m.onScreenshotEvent("c1", 1_000)
        assertEquals(1, m.activeCount(2_000))
        assertTrue(m.reset("c1"))
        assertTrue(m.onScreenshotEvent("c1", 2_000))
    }

    @Test
    fun activeCountCountsOnlyFresh() {
        val m = ScreenshotNoticeModel(dedupWindowMillis = 1_000)
        m.onScreenshotEvent("c1", 0)
        m.onScreenshotEvent("c2", 500)
        assertEquals(2, m.activeCount(600))
        assertEquals(1, m.activeCount(1_200))
    }
}
