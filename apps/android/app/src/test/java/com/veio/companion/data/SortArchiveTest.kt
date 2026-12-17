package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentSortMenuModelTest {

    private fun entries() = listOf(
        AttachmentSortMenuModel.Entry("1", "ب.png", 300, 100, "image"),
        AttachmentSortMenuModel.Entry("2", "أ.pdf", 100, 300, "file"),
        AttachmentSortMenuModel.Entry("3", "ج.ogg", 200, 200, "audio")
    )

    @Test
    fun sortByDateDesc() {
        val m = AttachmentSortMenuModel()
        assertTrue(m.set(AttachmentSortMenuModel.Key.DATE, AttachmentSortMenuModel.Dir.DESC))
        assertEquals(listOf("2", "3", "1"), m.apply(entries()).map { it.id })
    }

    @Test
    fun sortByNameAndSize() {
        val m = AttachmentSortMenuModel()
        m.set(AttachmentSortMenuModel.Key.NAME, AttachmentSortMenuModel.Dir.ASC)
        assertEquals(listOf("2", "1", "3"), m.apply(entries()).map { it.id })
        m.set(AttachmentSortMenuModel.Key.SIZE, AttachmentSortMenuModel.Dir.DESC)
        assertEquals(listOf("1", "3", "2"), m.apply(entries()).map { it.id })
    }

    @Test
    fun describeAndDefault() {
        val m = AttachmentSortMenuModel()
        assertEquals("فرز حسب التاريخ — تنازلي", m.describe())
        assertEquals(AttachmentSortMenuModel.Key.DATE, m.current().key)
    }
}

class ConversationArchiveModelTest {

    private fun conv(id: String, ts: Long) = ConversationArchiveModel.Conv(id, "عنوان " + id, ts)

    @Test
    fun archiveRules() {
        val a = ConversationArchiveModel()
        assertTrue(a.archive(conv("c1", 100), false))
        assertFalse(a.archive(conv("c1", 100), false)) // مكرر
        assertFalse(a.archive(conv("c2", 100), true))  // مثبتة ممنوعة
        assertFalse(a.archive(conv("", 100), false))
        assertTrue(a.isArchived("c1"))
        assertFalse(a.isArchived("c2"))
    }

    @Test
    fun restoreAndOrder() {
        val a = ConversationArchiveModel()
        a.archive(conv("c1", 100), false)
        a.archive(conv("c2", 200), false)
        assertEquals(listOf("c2", "c1"), a.list().map { it.id }) // الأحدث أولًا
        val restored = a.restore("c1")
        assertEquals("c1", restored?.id)
        assertNull(a.restore("c1"))
        assertFalse(a.isArchived("c1"))
    }

    @Test
    fun capacityDropsOldest() {
        val a = ConversationArchiveModel(capacity = 10)
        repeat(10) { i -> a.archive(conv("c" + i, i.toLong()), false) }
        a.archive(conv("cX", 999), false)
        assertEquals(10, a.size())
        assertFalse(a.isArchived("c0")) // الأقدم أُسقط
        assertTrue(a.isArchived("cX"))
        a.clear()
        assertEquals(0, a.size())
    }
}
