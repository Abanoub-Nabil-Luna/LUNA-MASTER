package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OfflineDraftQueueTest {

    @Test
    fun enqueuePeekConfirm() {
        val q = OfflineDraftQueue()
        assertTrue(q.enqueue("d1", "c1", "مرحبًا", 100))
        assertFalse(q.enqueue("d1", "c1", "مكرر", 101))
        assertFalse(q.enqueue("d2", "c1", "  ", 102)) // نص فارغ
        assertEquals("d1", q.peek()?.id)
        assertTrue(q.confirmSent("d1"))
        assertFalse(q.confirmSent("d1"))
        assertNull(q.peek())
        assertEquals(0, q.size())
    }

    @Test
    fun oldestDroppedAtCapacity() {
        val q = OfflineDraftQueue(capacity = 5)
        repeat(5) { i -> q.enqueue("d" + i, "c", "نص" + i, i.toLong()) }
        q.enqueue("d5", "c", "جديد", 99)
        assertEquals(5, q.size())
        assertEquals("d1", q.peek()?.id) // d0 أُسقط
        assertFalse(q.confirmSent("d0"))
    }

    @Test
    fun requeueToTailAndJail() {
        val q = OfflineDraftQueue()
        q.enqueue("a", "c", "أ", 1)
        q.enqueue("b", "c", "ب", 2)
        assertTrue(q.requeueFailed("a", 3))
        assertEquals("b", q.peek()?.id) // a انتقل للنهاية
        assertTrue(q.requeueFailed("a", 3))
        assertFalse(q.requeueFailed("a", 3)) // بلغ الحد → حجب
        assertNull(q.pendingFor("c").firstOrNull { it.id == "a" })
    }
}

class SendRetryPolicyTest {

    private val p = SendRetryPolicy(baseDelayMs = 1000, maxDelayMs = 8000, maxAttempts = 4)

    @Test
    fun exponentialCap() {
        assertEquals(1000, p.delayFor(1))
        assertEquals(2000, p.delayFor(2))
        assertEquals(4000, p.delayFor(3))
        assertEquals(8000, p.delayFor(4)) // سقف
        assertEquals(-1, p.delayFor(5))
        assertEquals(-1, p.delayFor(0))
    }

    @Test
    fun deterministicJitter() {
        val a = p.jitteredDelay("item1", 1)
        val b = p.jitteredDelay("item1", 1)
        assertEquals(a, b) // حتمي
        assertTrue(a >= 1000)
        assertTrue(a <= 1000 + 250) // جيتر حتى الربع
        val c = p.jitteredDelay("item2", 1)
        assertTrue(c >= 1000)
        assertEquals(-1, p.jitteredDelay("x", 9))
    }

    @Test
    fun attemptsGate() {
        assertTrue(p.canRetry(0))
        assertTrue(p.canRetry(3))
        assertFalse(p.canRetry(4))
        assertEquals(4, p.maxAttempts())
    }

    @Test
    fun boundsEnforced() {
        try {
            SendRetryPolicy(baseDelayMs = 50)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
        try {
            SendRetryPolicy(baseDelayMs = 5000, maxDelayMs = 1000)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
    }
}
