package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PendingAttachmentsModelTest {

    @Test
    fun addRemoveTotal() {
        val p = PendingAttachmentsModel()
        assertTrue(p.add("a", "صورة.png", 1000))
        assertTrue(p.add("b", "doc.pdf", 2000))
        assertEquals(3000, p.totalBytes())
        assertTrue(p.remove("a"))
        assertEquals(2000, p.totalBytes())
        assertEquals(1, p.count())
    }

    @Test
    fun totalCap() {
        val p = PendingAttachmentsModel(maxTotalBytes = 1000)
        assertTrue(p.add("a", "أ", 600))
        assertFalse(p.add("b", "ب", 500)) // يتجاوز
        assertTrue(p.add("c", "ج", 400))
        assertEquals(400, p.remainingBytes())
        assertTrue(p.canAdd(400))
        assertFalse(p.canAdd(401))
        assertFalse(p.canAdd(0))
    }

    @Test
    fun duplicateAndInvalid() {
        val p = PendingAttachmentsModel()
        assertTrue(p.add("a", "أ", 10))
        assertFalse(p.add("a", "آخر", 10))
        assertFalse(p.add("", "فارغ", 10))
        assertFalse(p.add("b", "", 10))
        assertFalse(p.add("c", "سالب", -1))
    }

    @Test
    fun orderStableAndClear() {
        val p = PendingAttachmentsModel()
        p.add("a", "أ", 1); p.add("b", "ب", 1)
        assertEquals(listOf("a", "b"), p.all().map { it.id })
        p.clear()
        assertEquals(0, p.count())
    }
}

class AttachmentIntegrityCheckerTest {

    private val c = AttachmentIntegrityChecker()

    @Test
    fun okCase() {
        val bytes = byteArrayOf(1, 2, 3, 4)
        val sum = c.checksum(bytes)
        assertTrue(c.verify(bytes, sum, 4) is AttachmentIntegrityChecker.Result.Ok)
        assertEquals("المرفق سليم", c.describe(c.verify(bytes, sum, 4)))
    }

    @Test
    fun sizeMismatch() {
        val bytes = byteArrayOf(1, 2, 3)
        val r = c.verify(bytes, c.checksum(bytes), 5)
        assertTrue(r is AttachmentIntegrityChecker.Result.Bad)
        assertTrue((r as AttachmentIntegrityChecker.Result.Bad).reason.contains("الحجم"))
    }

    @Test
    fun checksumMismatch() {
        val bytes = byteArrayOf(9, 9, 9)
        val r = c.verify(bytes, "deadbeefdeadbeef", 3)
        assertTrue(r is AttachmentIntegrityChecker.Result.Bad)
        assertTrue((r as AttachmentIntegrityChecker.Result.Bad).reason.contains("تالف"))
    }

    @Test
    fun negativeDeclaredSize() {
        val r = c.verify(byteArrayOf(1), "x", -1)
        assertTrue((r as AttachmentIntegrityChecker.Result.Bad).reason.contains("سالب"))
    }

    @Test
    fun checksumDeterministic() {
        val a = c.checksum(byteArrayOf(1, 2, 3))
        val b = c.checksum(byteArrayOf(1, 2, 3))
        val d = c.checksum(byteArrayOf(1, 2, 4))
        assertEquals(a, b)
        assertFalse(a == d)
    }
}
