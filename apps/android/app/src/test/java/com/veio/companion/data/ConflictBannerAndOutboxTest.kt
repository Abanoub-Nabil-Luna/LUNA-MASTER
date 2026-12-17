package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncConflictBannerTest {

    @Test
    fun reportAndResolve() {
        val b = SyncConflictBanner()
        assertTrue(b.report(SyncConflictBanner.Conflict("i1", "title", "س", "ر")))
        assertEquals(1, b.openCount())
        val resolved = b.resolve("i1|title", useServer = true)
        assertEquals("س", resolved?.serverValue)
        assertEquals(0, b.openCount())
        assertNull(b.resolve("i1|title", useServer = true))
    }

    @Test
    fun invalidReportRejected() {
        val b = SyncConflictBanner()
        assertFalse(b.report(SyncConflictBanner.Conflict("", "f", "س", "ر")))
        assertFalse(b.report(SyncConflictBanner.Conflict("i", "", "س", "ر")))
    }

    @Test
    fun cooldownRespected() {
        val b = SyncConflictBanner()
        b.report(SyncConflictBanner.Conflict("i", "f", "س", "ر"))
        assertFalse(b.shouldShow("i|f", lastShownMs = 1000, nowMs = 2000))
        assertTrue(b.shouldShow("i|f", lastShownMs = 1000, nowMs = 31_000))
        assertFalse(b.shouldShow("غير موجود", 0, 999_999))
    }

    @Test
    fun multipleConflictsTracked() {
        val b = SyncConflictBanner()
        b.report(SyncConflictBanner.Conflict("i1", "a", "س", "ر"))
        b.report(SyncConflictBanner.Conflict("i2", "a", "س", "ر"))
        b.report(SyncConflictBanner.Conflict("i1", "b", "س", "ر"))
        assertEquals(3, b.openCount())
        assertEquals(listOf("i1|a", "i1|b", "i2|a"), b.openKeys())
    }
}

class OutboxRetryModelTest {

    @Test
    fun enqueueDueSent() {
        val o = OutboxRetryModel()
        assertTrue(o.enqueue("m1", "نص", 0))
        assertEquals(1, o.due(0).size)
        assertTrue(o.markSent("m1"))
        assertEquals(0, o.size())
        assertFalse(o.markSent("m1"))
    }

    @Test
    fun failureBackoffAndDrop() {
        val o = OutboxRetryModel(maxAttempts = 3, baseDelayMs = 100)
        o.enqueue("m1", "نص", 0)
        assertTrue(o.markFailed("m1", 1000))
        assertEquals(1, o.attemptsOf("m1"))
        assertEquals(0, o.due(1000).size)       // التاريخ التالي 1100
        assertEquals(1, o.due(1100).size)
        o.markFailed("m1", 2000)
        o.markFailed("m1", 3000)
        assertEquals(0, o.size()) // استُنفدت المحاولات
    }

    @Test
    fun invalidEnqueueRejected() {
        val o = OutboxRetryModel()
        assertFalse(o.enqueue("", "نص", 0))
        assertFalse(o.enqueue("m1", "", 0))
        assertFalse(o.enqueue("m1", "x".repeat(64 * 1024 + 1), 0))
    }

    @Test
    fun capEnforced() {
        val o = OutboxRetryModel(maxItems = 2)
        o.enqueue("a", "p", 0)
        o.enqueue("b", "p", 0)
        assertFalse(o.enqueue("c", "p", 0))
    }

    @Test
    fun dueOrderingStable() {
        val o = OutboxRetryModel()
        o.enqueue("a", "p", 0)
        o.enqueue("b", "p", 0)
        assertEquals(listOf("a", "b"), o.due(10).map { it.id })
    }
}
