package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentThumbnailModelTest {

    private val t = AttachmentThumbnailModel()

    @Test
    fun shrinkKeepsRatio() {
        val d = t.thumbSize(1024, 512)!!
        assertEquals(256, d.width)
        assertEquals(128, d.height)
        val d2 = t.thumbSize(512, 1024)!!
        assertEquals(128, d2.width)
        assertEquals(256, d2.height)
    }

    @Test
    fun smallImagesUntouched() {
        val d = t.thumbSize(100, 50)!!
        assertEquals(100, d.width)
        assertEquals(50, d.height)
        assertFalse(t.needsShrink(100, 50))
        assertTrue(t.needsShrink(257, 10))
        assertNull(t.thumbSize(0, 100))
        assertNull(t.thumbSize(-5, 100))
    }

    @Test
    fun estimateAndRotation() {
        val b = t.estimateBytes(1024, 1024)!!
        assertTrue(b > 0)
        assertNull(t.estimateBytes(0, 0))
        assertNull(t.estimateBytes(100, 100, -1.0))
        assertEquals(0, t.normalizeRotation(0))
        assertEquals(90, t.normalizeRotation(450))
        assertEquals(270, t.normalizeRotation(-90))
    }
}

class AttachmentGalleryModelTest {

    private fun gallery(): AttachmentGalleryModel {
        val g = AttachmentGalleryModel()
        g.add("1", "image", "أ.jpg", 100, 300)
        g.add("2", "audio", "ب.ogg", 200, 100)
        g.add("3", "image", "ج.jpg", 50, 200)
        return g
    }

    @Test
    fun gridSortedAndFiltered() {
        val g = gallery()
        val all = g.grid()
        assertEquals(listOf("1", "3", "2"), all.map { it.id }) // الأحدث أولًا
        val images = g.grid("image")
        assertEquals(listOf("1", "3"), images.map { it.id })
        assertEquals(0, AttachmentGalleryModel().grid().size)
    }

    @Test
    fun selectionCapAndBytes() {
        val g = gallery()
        assertTrue(g.toggleSelect("1"))
        assertTrue(g.toggleSelect("2"))
        assertFalse(g.toggleSelect("ghost"))
        assertEquals(300, g.selectedBytes())
        assertTrue(g.toggleSelect("1")) // إلغاء
        assertEquals(200, g.selectedBytes())
        repeat(19) { i -> g.toggleSelect("x" + i) }
        assertFalse(g.toggleSelect("over")) // بلغ السقف 20
        g.clearSelection()
        assertEquals(0, g.selectedIds().size)
    }

    @Test
    fun addValidation() {
        val g = AttachmentGalleryModel()
        assertTrue(g.add("a", "image", "n.jpg", 1, 1))
        assertFalse(g.add("a", "image", "مكرر", 1, 1))
        assertFalse(g.add("", "image", "فارغ", 1, 1))
        assertFalse(g.add("b", "image", "سالب", -1, 1))
        assertEquals(1, g.size())
    }
}
