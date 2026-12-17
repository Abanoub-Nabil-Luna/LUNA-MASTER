package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ChatExportModelContractTest {

    private val exporter = ChatExportModel()

    @Test
    fun buildsHeaderAndLines() {
        val messages = listOf(
            ChatExportModel.Msg("2", "الطرف الآخر", "ثانيًا", 2000),
            ChatExportModel.Msg("1", "أنا", "أولًا", 1000)
        )
        val output = exporter.export(messages, "محادثة الاختبار")!!
        assertTrue(output.startsWith(exporter.header("محادثة الاختبار", 2)))
        assertTrue(output.contains("[أنا] أولًا"))
        assertTrue(output.contains("[الطرف الآخر] ثانيًا"))
    }

    @Test
    fun chronologicalOrder() {
        val output = exporter.export(
            listOf(
                ChatExportModel.Msg("2", "أنا", "ثاني", 2000),
                ChatExportModel.Msg("1", "الطرف الآخر", "أول", 1000)
            ),
            "م"
        )!!
        assertTrue(output.indexOf("أول") < output.indexOf("ثاني"))
    }

    @Test
    fun privacyRedactionApplied() {
        val output = exporter.export(
            listOf(ChatExportModel.Msg("1", "أنا", "اتصل على 0551234567", 1000)),
            "م"
        )!!
        assertTrue(output.contains("[بيانات محجوبة]"))
        assertFalse(output.contains("0551234567"))
    }

    @Test
    fun maxMessagesCapKeepsTheNewestMessages() {
        val many = (1..600).map {
            ChatExportModel.Msg("m$it", "أنا", "م$it", it.toLong())
        }
        val output = exporter.export(many, "م")!!
        assertEquals(500, output.lineSequence().count { it.startsWith("[أنا]") })
        assertTrue(output.contains("[أنا] م501"))
        assertFalse(output.contains("[أنا] م1\n"))
    }

    @Test
    fun newlinesAreFlattened() {
        val output = exporter.export(
            listOf(ChatExportModel.Msg("1", "أنا", "س1\nس2", 1)),
            "م"
        )!!
        assertTrue(output.contains("[أنا] س1 س2"))
        assertFalse(output.contains("س1\n"))
    }

    @Test
    fun stampFormat() {
        val stamp = exporter.stamp(86_400_000L + 5 * 3_600_000L + 30 * 60_000L)
        assertTrue(stamp.startsWith("ي1"))
        assertTrue(stamp.contains("05:30"))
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
