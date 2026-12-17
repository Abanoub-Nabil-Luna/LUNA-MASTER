package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ConnectionLatencyMeterTest {

    @Test
    fun emptyMeterIsUnknown() {
        val m = ConnectionLatencyMeter()
        assertNull(m.averageMs())
        assertEquals("unknown", m.quality())
        assertTrue(!m.shouldShrinkPayloads())
    }

    @Test
    fun fastSamplesAreExcellent() {
        val m = ConnectionLatencyMeter()
        m.recordSuccess(80); m.recordSuccess(120); m.recordSuccess(100)
        assertEquals(100L, m.averageMs())
        assertEquals("excellent", m.quality())
    }

    @Test
    fun moderateSamplesAreFast() {
        val m = ConnectionLatencyMeter()
        m.recordSuccess(400); m.recordSuccess(300)
        assertEquals("fast", m.quality())
    }

    @Test
    fun slowSamplesAreSlow() {
        val m = ConnectionLatencyMeter()
        repeat(10) { m.recordSuccess(1500) }
        assertEquals("slow", m.quality())
    }

    @Test
    fun verySlowSamplesShrinkPayloads() {
        val m = ConnectionLatencyMeter(maxSamples = 10)
        repeat(10) { m.recordSuccess(3000) }
        assertEquals("degraded", m.quality())
        assertTrue(m.shouldShrinkPayloads())
    }

    @Test
    fun failureEvictsOldestSample() {
        val m = ConnectionLatencyMeter()
        m.recordSuccess(100)
        m.recordSuccess(200)
        m.recordFailure()
        assertEquals(1, m.sampleCount())
        assertEquals(200L, m.averageMs())
    }

    @Test
    fun rollingWindowKeepsOnlyMaxSamples() {
        val m = ConnectionLatencyMeter(maxSamples = 3)
        m.recordSuccess(1); m.recordSuccess(2); m.recordSuccess(3); m.recordSuccess(100)
        assertEquals(3, m.sampleCount())
        assertEquals(35L, m.averageMs())
        assertEquals(1L, m.minMs())
        assertEquals(100L, m.maxMs())
    }

    @Test
    fun negativeLatencyRejected() {
        val m = ConnectionLatencyMeter()
        try {
            m.recordSuccess(-1)
            throw AssertionError("كان يجب أن يرفض زمنًا سالبًا")
        } catch (e: IllegalArgumentException) {
            assertTrue(e.message!!.contains("سالب"))
        }
    }

    @Test
    fun clearResetsEverything() {
        val m = ConnectionLatencyMeter()
        repeat(5) { m.recordSuccess(500) }
        m.clear()
        assertNull(m.averageMs())
        assertEquals(0, m.sampleCount())
    }
}

class NotificationDigestComposerTest {

    private fun n(
        source: String = "wa", label: String = "واتساب",
        title: String = "رسالة", body: String = "مرحبا", at: Long = 0
    ) = NotificationDigestComposer.SourceNotification(source, label, title, body, at)

    @Test
    fun emptyGroupIsEmptyDigest() {
        val d = NotificationDigestComposer().compose("واتساب", emptyList())
        assertEquals("", d.title)
        assertTrue(d.bodyLines.isEmpty())
        assertEquals(0, d.included)
    }

    @Test
    fun countsInTitleAndKeepsNewestFirst() {
        val d = NotificationDigestComposer().compose(
            "واتساب",
            listOf(n(title = "قديم", at = 100), n(title = "جديد", at = 200))
        )
        assertTrue(d.title.contains("2 إشعار"))
        assertTrue(d.bodyLines[0].contains("جديد"))
        assertTrue(d.bodyLines[1].contains("قديم"))
    }

    @Test
    fun omittedItemsSummarizedInArabic() {
        val items = (1..8).map { n(title = "عنوان $it", at = it.toLong()) }
        val d = NotificationDigestComposer(maxItems = 5).compose("تيليجرام", items)
        assertEquals(5, d.included)
        assertEquals(3, d.omitted)
        assertTrue(d.bodyLines.last().contains("3 إشعارات أخرى"))
    }

    @Test
    fun longTitleTruncatedWithEllipsis() {
        val long = "ط".repeat(100)
        val d = NotificationDigestComposer(maxTitleChars = 10).compose("م", listOf(n(title = long)))
        assertTrue(d.bodyLines[0].length <= 10)
        assertTrue(d.bodyLines[0].endsWith("…"))
    }

    @Test
    fun newlinesInBodyFlattened() {
        val d = NotificationDigestComposer().compose("م", listOf(n(body = "سطر1\nسطر2")))
        assertTrue(d.bodyLines[0].contains("سطر1 سطر2"))
        assertTrue(!d.bodyLines[0].contains('\n'))
    }

    @Test
    fun blankBodyOmittedFromLine() {
        val d = NotificationDigestComposer().compose("م", listOf(n(title = "فقط عنوان", body = "   ")))
        assertEquals("فقط عنوان", d.bodyLines[0])
    }

    @Test
    fun blankTitleFallsBack() {
        val d = NotificationDigestComposer().compose("م", listOf(n(title = "", body = "نص")))
        assertTrue(d.bodyLines[0].contains("إشعار"))
    }

    @Test
    fun multiDigestGroupsBySourceAndSortsByActivity() {
        val items = listOf(
            n(source = "wa", label = "واتساب", at = 1),
            n(source = "wa", at = 2),
            n(source = "wa", at = 3),
            n(source = "tg", label = "تيليجرام", at = 4)
        )
        val digests = NotificationDigestComposer().composeMulti(items)
        assertEquals(2, digests.size)
        assertEquals(3, digests[0].included)
        assertTrue(digests[0].title.startsWith("واتساب"))
    }

    @Test
    fun digestNeverExceedsConfiguredMax() {
        val items = (1..50).map { n(at = it.toLong()) }
        val d = NotificationDigestComposer(maxItems = 5).compose("م", items)
        assertTrue(d.bodyLines.size <= 6) // 5 بنود + سطر الخلاصة
        assertEquals(5, d.included)
        assertEquals(45, d.omitted)
    }
}
