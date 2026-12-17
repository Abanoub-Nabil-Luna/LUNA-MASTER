package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentDisplayFormatterTest {

    private val f = AttachmentDisplayFormatter()

    @Test
    fun describe() {
        val d = f.describe(AttachmentDisplayFormatter.Kind.IMAGE, 2048, "صورة-طويلة-جدا-للاختبار-فوق-الحد-المسموح-بيه.png")
        assertTrue(d.startsWith("صورة • 2 ك.ب"))
        assertTrue(d.length < 60)
    }

    @Test
    fun humanSize() {
        assertEquals("512 بايت", f.humanSize(512))
        assertEquals("1 ك.ب", f.humanSize(1024))
        assertEquals("3 م.ب", f.humanSize(3L * 1024 * 1024))
        assertEquals("—", f.humanSize(-5))
    }

    @Test
    fun previewAndDownloadRules() {
        assertTrue(f.showPreview(AttachmentDisplayFormatter.Kind.IMAGE, AttachmentDisplayFormatter.Net.WIFI))
        assertFalse(f.showPreview(AttachmentDisplayFormatter.Kind.OTHER, AttachmentDisplayFormatter.Net.WIFI))
        assertFalse(f.showPreview(AttachmentDisplayFormatter.Kind.IMAGE, AttachmentDisplayFormatter.Net.OFFLINE))
        assertFalse(f.showDownload(AttachmentDisplayFormatter.Net.OFFLINE))
        assertTrue(f.showDownload(AttachmentDisplayFormatter.Net.CELLULAR))
    }

    @Test
    fun cellularLimits() {
        assertTrue(f.canPreviewOnCellular(AttachmentDisplayFormatter.Kind.IMAGE, 1024))
        assertFalse(f.canPreviewOnCellular(AttachmentDisplayFormatter.Kind.IMAGE, 3L * 1024 * 1024))
        assertFalse(f.canPreviewOnCellular(AttachmentDisplayFormatter.Kind.PDF, 100))
    }
}

class QuickReplyGridTest {

    @Test
    fun usageRanks() {
        val g = QuickReplyGrid()
        g.add("ok", 0)
        g.add("thanks", 2)
        g.add("later", 1)
        assertEquals(listOf("thanks", "later", "ok"), g.visible())
        g.use("ok")
        assertEquals(1, g.useCount("ok"))
    }

    @Test
    fun maxVisibleCap() {
        val g = QuickReplyGrid(maxVisible = 2)
        g.add("a", 1); g.add("b", 2); g.add("c", 3)
        assertEquals(listOf("c", "b"), g.visible())
    }

    @Test
    fun addAccumulates() {
        val g = QuickReplyGrid()
        g.add("ok", 1)
        g.add("ok", 2)
        assertEquals(3, g.useCount("ok"))
        assertEquals(1, g.size())
    }

    @Test
    fun invalidUse() {
        val g = QuickReplyGrid()
        assertFalse(g.use("ghost"))
        assertFalse(g.add("", 0))
        assertFalse(g.add("x", -1))
        assertEquals(0, g.useCount("ghost"))
    }
}
