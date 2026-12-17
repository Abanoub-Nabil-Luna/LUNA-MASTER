package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ChatExportModelTest {

    private val e = ChatExportModel()

    @Test
    fun buildsHeaderAndLines() {
        val x = e.build("محادثة الاختبار", listOf(
            ChatExportModel.Message("مرحبا", 1000, fromMe = true),
            ChatExportModel.Message("أهلا", 2000, fromMe = false)
        ))
        assertTrue(x.header.contains("محادثة الاختبار"))
        assertTrue(x.header.contains("2 رسالة"))
        assertEquals(2, x.lines.size)
        assertTrue(x.lines[0].startsWith("أنا"))
        assertTrue(x.lines[1].startsWith("الطرف الآخر"))
    }

    @Test
    fun chronologicalOrder() {
        val x = e.build("م", listOf(
            ChatExportModel.Message("ثاني", 2000, true),
            ChatExportModel.Message("أول", 1000, false)
        ))
        assertTrue(x.lines[0].contains("أول"))
    }

    @Test
    fun privacyRedactionApplied() {
        val x = e.build("م", listOf(
            ChatExportModel.Message("اتصل على 0551234567", 1000, true)
        ))
        assertTrue(x.redactionsApplied >= 1)
        assertTrue(!x.asText(x).contains("0551234567"))
    }

    @Test
    fun maxMessagesCap() {
        val many = (1..600).map { ChatExportModel.Message("م$it", it.toLong(), true) }
        val x = e.build("م", many)
        assertEquals(500, x.lines.size)
        assertTrue(x.asText(x).contains("م501")) // الأحدث محفوظة
        assertTrue(!x.asText(x).contains("م1:"))
    }

    @Test
    fun newlinesFlattened() {
        val x = e.build("م", listOf(ChatExportModel.Message("س1\nس2", 1, true)))
        assertTrue(!x.asText(x).contains("س1\n"))
    }

    @Test
    fun stampFormat() {
        val s = e.stamp(86400_000L + 5 * 3600_000 + 30 * 60_000)
        assertTrue(s.startsWith("ي1"))
        assertTrue(s.contains("05:30"))
    }
}

class ConversationArchiverTest {

    private val a = ConversationArchiver(maxArchived = 3)

    @Test
    fun archiveAndList() {
        val r = a.archive("c1", "محادثة العمل", 10, 1000)
        assertTrue(r.ok)
        assertEquals(1, a.count())
        assertEquals("محادثة العمل", a.all()[0].title)
    }

    @Test
    fun duplicateIdRejected() {
        a.archive("c1", "أ", 1, 1)
        val r = a.archive("c1", "ب", 1, 2)
        assertFalse(r.ok)
        assertTrue(r.reason.contains("مسبقًا"))
    }

    @Test
    fun invalidInputsRejected() {
        assertFalse(a.archive("", "عنوان", 1, 1).ok)
        assertFalse(a.archive("x", "عنوان", -1, 1).ok)
    }

    @Test
    fun restoreRemovesAndReturns() {
        a.archive("c1", "مؤتمرات", 5, 1)
        val restored = a.restore("c1")
        assertEquals("مؤتمرات", restored!!.title)
        assertEquals(0, a.count())
        assertNull(a.restore("c1"))
    }

    @Test
    fun searchByTitle() {
        a.archive("1", "العمل اليومي", 1, 1)
        a.archive("2", "العائلة", 1, 2)
        assertEquals(1, a.search("عائلة").size)
        assertEquals(0, a.search("").size)
        assertEquals(2, a.search("ال").size)
    }

    @Test
    fun capEvictsOldest() {
        a.archive("1", "أ", 1, 1000)
        a.archive("2", "ب", 1, 2000)
        a.archive("3", "ج", 1, 3000)
        a.archive("4", "د", 1, 4000)
        assertEquals(3, a.count())
        assertTrue(a.all().none { it.id == "1" })
    }

    @Test
    fun titleCleaned() {
        a.archive("x", "  كلمات   متفرقة  ", 1, 1)
        assertEquals("كلمات متفرقة", a.all()[0].title)
    }

    @Test
    fun deleteWorks() {
        a.archive("x", "عنوان", 1, 1)
        assertTrue(a.delete("x"))
        assertFalse(a.delete("x"))
    }
}
