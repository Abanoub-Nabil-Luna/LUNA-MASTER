package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MessageDeliveryTrackerTest {

    private val t = MessageDeliveryTracker()

    @Test
    fun lifecycleSentToRead() {
        assertTrue(t.markSent("m1", 1000))
        assertEquals(MessageDeliveryTracker.Status.SENT, t.statusOf("m1"))
        assertTrue(t.markDelivered("m1", 2000))
        assertTrue(t.markRead("m1", 3000))
        assertEquals(MessageDeliveryTracker.Status.READ, t.statusOf("m1"))
    }

    @Test
    fun readFillsDeliveredTime() {
        t.markSent("m1", 1000)
        t.markRead("m1", 2000)
        assertEquals(2000L, t.all()[0].deliveredAtMs)
        assertEquals(2000L, t.all()[0].readAtMs)
    }

    @Test
    fun unknownIdRejected() {
        assertFalse(t.markDelivered("ghost", 1))
        assertFalse(t.markRead("ghost", 1))
        assertFalse(t.markLost("ghost"))
    }

    @Test
    fun transitionsGuarded() {
        t.markSent("m1", 1000)
        t.markDelivered("m1", 2000)
        assertFalse(t.markDelivered("m1", 3000))
        t.markRead("m1", 3000)
        assertFalse(t.markRead("m1", 4000))
        assertFalse(t.markLost("m1"))
    }

    @Test
    fun sweepAges() {
        t.markSent("a", 0)
        t.markSent("b", 0)
        assertEquals(0, t.sweep(60_000))
        assertEquals(2, t.sweep(2 * 60_000 + 1))
        assertEquals(MessageDeliveryTracker.Status.STALE, t.statusOf("a"))
        assertEquals(2, t.sweep(10 * 60_000 + 5))
        assertEquals(MessageDeliveryTracker.Status.LOST, t.statusOf("a"))
        assertEquals(listOf("a", "b"), t.lostIds())
    }

    @Test
    fun blankIdRejected() {
        assertFalse(t.markSent("", 1))
        assertFalse(t.markSent("  ", 1))
    }

    @Test
    fun capEvictsOldest() {
        val small = MessageDeliveryTracker(maxTracked = 2)
        small.markSent("1", 1)
        small.markSent("2", 2)
        small.markSent("3", 3)
        assertEquals(2, small.size())
        assertNull(small.statusOf("1"))
    }
}

class ReadReceiptModelTest {

    private val r = ReadReceiptModel(batchDelayMs = 60_000)

    @Test
    fun batching() {
        r.onOpened("a", 1000, sensitive = false)
        r.onOpened("b", 2000, sensitive = false)
        assertFalse(r.readyToFlush(30_000))
        assertTrue(r.readyToFlush(60_000))
        assertEquals(listOf("a", "b"), r.flush())
        assertEquals(0, r.pendingCount())
        assertFalse(r.readyToFlush(999_999))
    }

    @Test
    fun sensitiveNeverReceipt() {
        r.onOpened("sec", 1000, sensitive = true)
        assertEquals(0, r.pendingCount())
    }

    @Test
    fun duplicatesCollapsed() {
        r.onOpened("a", 1000, false)
        r.onOpened("a", 2000, false)
        assertEquals(1, r.pendingCount())
    }

    @Test
    fun blankIgnored() {
        r.onOpened("", 1000, false)
        assertEquals(0, r.pendingCount())
    }

    @Test
    fun readTickOnlyForRead() {
        assertTrue(r.showReadTick(MessageDeliveryTracker.Status.READ))
        assertFalse(r.showReadTick(MessageDeliveryTracker.Status.SENT))
        assertFalse(r.showReadTick(null))
    }
}

class TypingEchoSuppressorTest {

    @Test
    fun firstShownSecondSuppressed() {
        val s = TypingEchoSuppressor(windowMs = 8_000)
        assertTrue(s.shouldShow("conv1", 1000))
        assertFalse(s.shouldShow("conv1", 5000))
        assertTrue(s.shouldShow("conv1", 9_000))
    }

    @Test
    fun conversationsIndependent() {
        val s = TypingEchoSuppressor()
        assertTrue(s.shouldShow("a", 1000))
        assertTrue(s.shouldShow("b", 1000))
        assertEquals(2, s.trackedCount())
    }

    @Test
    fun stopAllowsImmediateShow() {
        val s = TypingEchoSuppressor(windowMs = Long.MAX_VALUE)
        assertTrue(s.shouldShow("a", 1000))
        s.onStop("a")
        assertTrue(s.shouldShow("a", 1001))
        assertEquals(1, s.trackedCount())
    }

    @Test
    fun capEvictsOldest() {
        val s = TypingEchoSuppressor(maxTracked = 2)
        s.shouldShow("a", 1000)
        s.shouldShow("b", 2000)
        s.shouldShow("c", 3000)
        assertEquals(2, s.trackedCount())
        assertTrue(s.shouldShow("a", 3100))
    }
}
