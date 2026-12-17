package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentSortModelTest {

    private val items = listOf(
        AttachmentSortModel.Item("a", "pic.png", 300, 10),
        AttachmentSortModel.Item("b", "doc.pdf", 100, 30),
        AttachmentSortModel.Item("c", "note.txt", 200, 20)
    )

    @Test
    fun newestDesc() {
        val s = AttachmentSortModel()
        assertEquals(listOf("b", "c", "a"), s.sort(items).map { it.id })
    }

    @Test
    fun sizeToggle() {
        val s = AttachmentSortModel()
        s.setKey(AttachmentSortModel.Key.SIZE)
        assertEquals(listOf("b", "c", "a"), s.sort(items).map { it.id }) // تنازلي
        s.toggleDir()
        assertEquals(listOf("b", "c", "a").reversed(), s.sort(items).map { it.id })
    }

    @Test
    fun nameAsc() {
        val s = AttachmentSortModel()
        s.setKey(AttachmentSortModel.Key.NAME)
        s.toggleDir()
        assertEquals(listOf("a", "b", "c"), s.sort(items).map { it.id })
    }

    @Test
    fun tieBrokenById() {
        val s = AttachmentSortModel()
        val ties = listOf(
            AttachmentSortModel.Item("z", "x.png", 5, 10),
            AttachmentSortModel.Item("a", "y.png", 5, 10)
        )
        assertEquals(listOf("a", "z"), s.sort(ties).map { it.id })
    }

    @Test
    fun paging() {
        val s = AttachmentSortModel()
        assertEquals(listOf("a"), s.page(listOf("a", "b", "c", "d", "e").map { AttachmentSortModel.Item(it, it, 1, 1) }, 1, 2).map { it.id })
        assertEquals(emptyList<AttachmentSortModel.Item>(), s.page(emptyList(), 0, 2))
        assertEquals(3, s.totalPages(5, 2))
        assertEquals(0, s.totalPages(0, 2))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badPageSizeThrows() {
        AttachmentSortModel().page(emptyList(), 0, 0)
    }
}

class GalleryGridModelTest {

    @Test
    fun layoutCells() {
        val g = GalleryGridModel(columns = 2)
        val cells = g.layout(5)
        assertEquals(5, cells.size)
        assertEquals(0, cells[0].row); assertEquals(0, cells[0].col)
        assertEquals(1, cells[1].row); assertEquals(1, cells[1].col)
        assertEquals(2, cells[4].row); assertEquals(1, cells[4].col)
        assertEquals(3, g.rowsFor(5))
    }

    @Test
    fun columnsClamped() {
        val g = GalleryGridModel()
        assertFalse(g.setColumns(1))
        assertFalse(g.setColumns(5))
        assertTrue(g.setColumns(4))
        assertEquals(4, g.columnsValue())
        assertEquals(0, g.rowsFor(0))
    }

    @Test
    fun selectionCap() {
        val g = GalleryGridModel()
        g.setMaxSelection(2)
        assertTrue(g.toggle("a"))
        assertTrue(g.toggle("b"))
        assertFalse(g.toggle("c"))
        assertEquals(listOf("a", "b"), g.selection())
        assertEquals("b", g.lastSelected())
        assertTrue(g.toggle("a")) // إزالة
        assertTrue(g.toggle("c"))
    }

    @Test
    fun clearSelection() {
        val g = GalleryGridModel()
        g.toggle("a")
        g.clearSelection()
        assertEquals(emptyList<String>(), g.selection())
        assertNull(g.lastSelected())
    }

    @Test(expected = IllegalArgumentException::class)
    fun badColumnsThrow() {
        GalleryGridModel(columns = 1)
    }
}
