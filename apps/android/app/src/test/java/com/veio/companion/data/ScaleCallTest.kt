package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لتصغير الصور وسجل المكالمات. */
class ScaleCallTest {

    // ——— ImageDownscaleModel ———

    @Test
    fun chatTargetScalesDownKeepingRatio() {
        val d = ImageDownscaleModel()
        val (w, h) = d.targetDimensions(3200, 1600, ImageDownscaleModel.Use.CHAT)
        assertEquals(1600, w)
        assertEquals(800, h)
        assertTrue(d.needsDownscale(3200, 1600, ImageDownscaleModel.Use.CHAT))
    }

    @Test
    fun neverUpscales() {
        val d = ImageDownscaleModel()
        val (w, h) = d.targetDimensions(300, 200, ImageDownscaleModel.Use.CHAT)
        assertEquals(300, w)
        assertEquals(200, h)
        assertFalse(d.needsDownscale(300, 200, ImageDownscaleModel.Use.CHAT))
    }

    @Test
    fun thumbnailTarget() {
        val d = ImageDownscaleModel()
        val (w, h) = d.targetDimensions(1024, 512, ImageDownscaleModel.Use.THUMBNAIL)
        assertEquals(256, w)
        assertEquals(128, h)
    }

    @Test
    fun estimateAndPlanText() {
        val d = ImageDownscaleModel()
        assertEquals(82, d.estimateBytes(100, ImageDownscaleModel.Use.CHAT))
        assertTrue(d.planText(3200, 1600, ImageDownscaleModel.Use.CHAT).contains("تصغير"))
        assertTrue(d.planText(100, 100, ImageDownscaleModel.Use.CHAT).contains("بلا تصغير"))
    }

    // ——— CallLogModel ———

    @Test
    fun logKindsAndMissedRule() {
        val c = CallLogModel()
        assertTrue(c.log("c1", CallLogModel.Kind.OUTGOING, 300, 100))
        assertTrue(c.log("c2", CallLogModel.Kind.MISSED, 0, 200))
        assertFalse(c.log("c3", CallLogModel.Kind.MISSED, 120, 300))
        assertEquals(2, c.size())
    }

    @Test
    fun countsAndMinutes() {
        val c = CallLogModel()
        c.log("c1", CallLogModel.Kind.INCOMING, 600, 0)
        c.log("c1", CallLogModel.Kind.OUTGOING, 120, 1)
        c.log("c2", CallLogModel.Kind.MISSED, 0, 2)
        assertEquals(1, c.counts()[CallLogModel.Kind.INCOMING])
        assertEquals(12, c.totalMinutes())
        assertTrue(c.summaryLine().contains("3 مكالمات"))
        assertTrue(c.summaryLine().contains("فائتة: 1"))
    }

    @Test
    fun perConversationNewestFirst() {
        val c = CallLogModel()
        c.log("c1", CallLogModel.Kind.OUTGOING, 60, 100)
        c.log("c1", CallLogModel.Kind.INCOMING, 60, 300)
        c.log("c2", CallLogModel.Kind.OUTGOING, 60, 200)
        val list = c.forConversation("c1")
        assertEquals(300, list[0].atMillis)
        assertEquals(2, list.size)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeDurationRejected() {
        CallLogModel().log("c", CallLogModel.Kind.INCOMING, -5, 0)
    }
}
