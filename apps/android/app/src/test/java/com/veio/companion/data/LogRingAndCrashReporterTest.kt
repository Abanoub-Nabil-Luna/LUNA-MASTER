package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class LogRingBufferTest {

    @Test
    fun keepsOnlyCapacity() {
        val r = LogRingBuffer(capacity = 3)
        r.append("a"); r.append("b"); r.append("c"); r.append("d")
        assertEquals(listOf("b", "c", "d"), r.snapshot())
        assertEquals(1, r.droppedCount())
    }

    @Test
    fun longLinesTruncated() {
        val r = LogRingBuffer()
        val long = "x".repeat(600)
        r.append(long)
        assertEquals(513, r.snapshot()[0].length)
    }

    @Test
    fun blankIgnored() {
        val r = LogRingBuffer()
        r.append("  ")
        assertEquals(0, r.size())
    }

    @Test
    fun lastSubset() {
        val r = LogRingBuffer(capacity = 5)
        for (i in 1..5) r.append("l" + i)
        assertEquals(listOf("l4", "l5"), r.last(2))
        assertEquals(emptyList<String>(), r.last(0))
    }

    @Test
    fun clearResetsAll() {
        val r = LogRingBuffer(capacity = 2)
        r.append("a"); r.append("b")
        r.clear()
        assertEquals(0, r.size())
        assertEquals(0, r.droppedCount())
    }

    @Test
    fun dumpNewlineJoined() {
        val r = LogRingBuffer()
        r.append("a"); r.append("b")
        assertEquals("a\nb", r.dump())
    }
}

class CompanionCrashReporterLocalTest {

    @Test
    fun reportContainsEssentials() {
        val c = CompanionCrashReporterLocal(appVersion = "2.5.1")
        c.log("بدء المزامنة")
        c.log("رفع مرفق")
        val rep = c.buildReport(IllegalStateException("فشل الاتصال"), nowMs = 42)
        assertTrue(rep.body.contains("2.5.1"))
        assertTrue(rep.body.contains("IllegalStateException"))
        assertTrue(rep.body.contains("فشل الاتصال"))
        assertTrue(rep.body.contains("رفع مرفق"))
        assertTrue(rep.shareable)
        assertEquals("عطل: IllegalStateException", rep.title)
    }

    @Test
    fun hugeReportTruncated() {
        val c = CompanionCrashReporterLocal(maxReportChars = 100)
        val rep = c.buildReport(RuntimeException("x"), 1)
        assertTrue(rep.body.length <= 120)
        assertTrue(rep.body.contains("(مقطوع)"))
        assertEquals(false, rep.shareable)
    }

    @Test
    fun crashCounterIncrements() {
        val c = CompanionCrashReporterLocal()
        c.buildReport(RuntimeException("a"), 1)
        c.buildReport(RuntimeException("b"), 2)
        assertEquals(2, c.crashCountValue())
    }

    @Test
    fun clearLogsBetweenReports() {
        val c = CompanionCrashReporterLocal()
        c.log("قديم")
        c.clearLogs()
        val rep = c.buildReport(RuntimeException("x"), 1)
        assertEquals(false, rep.body.contains("قديم"))
    }
}
