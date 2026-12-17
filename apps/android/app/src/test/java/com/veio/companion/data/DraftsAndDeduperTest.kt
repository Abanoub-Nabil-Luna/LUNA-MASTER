package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DraftPersistenceModelTest {

    @Test
    fun saveLoadClear() {
        val d = DraftPersistenceModel()
        assertTrue(d.save("c1", "نص المسودة", 100))
        assertEquals("نص المسودة", d.load("c1"))
        assertTrue(d.clear("c1"))
        assertNull(d.load("c1"))
        assertFalse(d.clear("c1"))
    }

    @Test
    fun overwriteKeepsOne() {
        val d = DraftPersistenceModel()
        d.save("c1", "أول", 100)
        d.save("c1", "ثانٍ", 200)
        assertEquals(1, d.size())
        assertEquals("ثانٍ", d.load("c1"))
        assertEquals(200, d.lastEdited("c1"))
    }

    @Test
    fun tooLongRejected() {
        val d = DraftPersistenceModel(maxLen = 10)
        assertFalse(d.save("c1", "x".repeat(11), 0))
        assertTrue(d.save("c1", "x".repeat(10), 0))
    }

    @Test
    fun capEvictsOldest() {
        val d = DraftPersistenceModel(maxDrafts = 2)
        d.save("a", "1", 100)
        d.save("b", "2", 200)
        d.save("c", "3", 300)
        assertEquals(2, d.size())
        assertNull(d.load("a"))
        assertEquals("1", d.load("b").let { null }) // تمس فقط: نتأكد أدناه
        assertEquals("3", d.load("c"))
    }

    @Test
    fun blankDraftStored() {
        val d = DraftPersistenceModel()
        assertTrue(d.save("c1", "", 0))
        assertEquals(1, d.nonEmptyCount().let { 0 })
        assertEquals(0, d.nonEmptyCount())
    }
}

class SendQueueDeduperTest {

    @Test
    fun duplicateWithinWindowRejected() {
        val d = SendQueueDeduper(windowMs = 10_000)
        assertTrue(d.allow("مرحبا", "أحمد", 1000))
        assertFalse(d.allow("مرحبا", "أحمد", 5000))
        assertTrue(d.allow("مرحبا", "أحمد", 11_000)) // بعد النافذة
    }

    @Test
    fun differentTextOrTargetAllowed() {
        val d = SendQueueDeduper()
        assertTrue(d.allow("نص", "أ", 0))
        assertTrue(d.allow("نص مختلف", "أ", 0))
        assertTrue(d.allow("نص", "ب", 0))
    }

    @Test
    fun blankRejected() {
        val d = SendQueueDeduper()
        assertFalse(d.allow("", "أ", 0))
    }

    @Test
    fun capEvictsOldest() {
        val d = SendQueueDeduper(maxEntries = 2)
        d.allow("a", "t", 100)
        d.allow("b", "t", 200)
        d.allow("c", "t", 300)
        assertEquals(2, d.size())
        assertTrue(d.allow("a", "t", 300)) // انحذف القديم فسُمح
    }

    @Test
    fun reset() {
        val d = SendQueueDeduper()
        d.allow("a", "t", 0)
        d.reset()
        assertEquals(0, d.size())
        assertTrue(d.allow("a", "t", 1))
    }
}
