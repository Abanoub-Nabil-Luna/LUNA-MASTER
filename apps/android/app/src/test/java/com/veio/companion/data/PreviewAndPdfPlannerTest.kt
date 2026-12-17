package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentPreviewGeneratorTest {

    private val g = AttachmentPreviewGenerator()

    @Test
    fun kinds() {
        assertEquals(AttachmentPreviewGenerator.Kind.IMAGE, g.kindFor("pic.JPG"))
        assertEquals(AttachmentPreviewGenerator.Kind.PDF, g.kindFor("doc.pdf"))
        assertEquals(AttachmentPreviewGenerator.Kind.AUDIO, g.kindFor("note.m4a"))
        assertEquals(AttachmentPreviewGenerator.Kind.TEXT, g.kindFor("readme.md"))
        assertEquals(AttachmentPreviewGenerator.Kind.OTHER, g.kindFor("blob.xyz"))
    }

    @Test
    fun thumbKeepsAspect() {
        val (w, h) = g.thumbnailDims(400, 200)
        assertEquals(200, w)
        assertEquals(100, h)
    }

    @Test
    fun thumbSmallScalesUp() {
        val (w, h) = g.thumbnailDims(50, 50)
        assertEquals(200, w)
        assertEquals(200, h)
    }

    @Test(expected = IllegalArgumentException::class)
    fun thumbBadDimsThrow() {
        g.thumbnailDims(0, 10)
    }

    @Test
    fun sizeFormatting() {
        assertEquals("512 B", g.formatSize(512))
        assertEquals("2 KB", g.formatSize(2048))
        assertTrue(g.formatSize(3 * 1024 * 1024).endsWith("MB"))
    }

    @Test
    fun previewLabelCarriesSize() {
        val p = g.previewFor("doc.pdf", 2048)
        assertEquals("مستند PDF — 2 KB", p.label)
        assertTrue(p.needsThumbnail)
    }
}

class PdfPagePlannerTest {

    private val p = PdfPagePlanner(freePageLimit = 10)

    @Test
    fun planWithinFree() {
        val plan = p.plan(5, 400)
        assertEquals(5, plan.previewablePages)
        assertEquals(false, plan.needsUpgrade)
        assertEquals(listOf(1, 2, 3, 4, 5), p.visiblePageIndexes(plan))
    }

    @Test
    fun planBeyondFree() {
        val plan = p.plan(25, 400)
        assertEquals(10, plan.previewablePages)
        assertTrue(plan.needsUpgrade)
        assertEquals(15, p.remainingPages(plan))
    }

    @Test
    fun widthCapped() {
        val plan = p.plan(1, 2000)
        assertEquals(600, plan.pageWidthPx)
    }

    @Test
    fun heightFollowsAspect() {
        val plan = p.plan(1, 400)
        assertEquals(400, plan.pageWidthPx)
        assertEquals(565, plan.pageHeightPx)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativePagesThrow() {
        p.plan(-1, 400)
    }

    @Test
    fun emptyPlan() {
        val plan = p.plan(0, 400)
        assertEquals(0, plan.previewablePages)
        assertEquals(emptyList<Int>(), p.visiblePageIndexes(plan))
    }
}
