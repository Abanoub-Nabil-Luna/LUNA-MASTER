package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncEventLogTest {

    @Test
    fun logAndRead() {
        val l = SyncEventLog()
        assertTrue(l.log("sync", "بدأت", 100))
        assertTrue(l.log("error", "فشل رفع", 200))
        assertEquals(2, l.size())
        assertEquals("error", l.lastError()?.kind)
        assertEquals(listOf("sync", "error"), l.kinds())
    }

    @Test
    fun capEvictsOldest() {
        val l = SyncEventLog(capacity = 2)
        l.log("a", "1", 1)
        l.log("b", "2", 2)
        l.log("c", "3", 3)
        assertEquals(listOf("b", "c"), l.all().map { it.kind })
    }

    @Test
    fun filterByKind() {
        val l = SyncEventLog()
        l.log("sync", "1", 1)
        l.log("error", "2", 2)
        l.log("sync", "3", 3)
        assertEquals(2, l.filtered("sync").size)
        assertEquals(2, l.filtered(null).size)
    }

    @Test
    fun invalidRejected() {
        val l = SyncEventLog()
        assertFalse(l.log("", "نص", 1))
        assertFalse(l.log("kind", "x".repeat(201), 1))
        assertEquals(0, l.size())
    }

    @Test
    fun clearAndIds() {
        val l = SyncEventLog()
        l.log("a", "1", 1)
        l.clear()
        assertEquals(0, l.size())
        l.log("b", "2", 2)
        assertEquals(2, l.all()[0].id) // العداد لا يتصفر
        assertNull(SyncEventLog().lastError())
    }
}

class LogViewFilterTest {

    private fun ev(kind: String, detail: String, at: Long) = SyncEventLog.Ev(1, kind, detail, at)

    @Test
    fun kindAndTextFilters() {
        val f = LogViewFilter(kinds = setOf("sync"), freeText = "رفع")
        assertTrue(f.matches("sync", "رفع ملف", 100))
        assertFalse(f.matches("error", "رفع ملف", 100))
        assertFalse(f.matches("sync", "تنزيل ملف", 100))
    }

    @Test
    fun timeRange() {
        val f = LogViewFilter(fromMs = 100, toMs = 200)
        assertTrue(f.matches("any", "", 150))
        assertFalse(f.matches("any", "", 50))
        assertFalse(f.matches("any", "", 300))
    }

    @Test
    fun applyCaps() {
        val f = LogViewFilter(kinds = setOf("sync"))
        val log = (1..10).map { ev("sync", "e$it", it.toLong()) } + ev("error", "x", 11)
        assertEquals(5, f.apply(log, maxResults = 5).size)
    }

    @Test
    fun describeEmptyAndFilled() {
        assertEquals("بلا مرشح", LogViewFilter().describe())
        val d = LogViewFilter(kinds = setOf("b", "a"), freeText = "نص").describe()
        assertTrue(d.contains("أنواع: a، b"))
        assertTrue(d.contains("نص: نص"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badRangeThrows() {
        LogViewFilter(fromMs = 200, toMs = 100)
    }

    @Test(expected = IllegalArgumentException::class)
    fun badMaxThrows() {
        LogViewFilter().apply(emptyList(), maxResults = 0)
    }
}
