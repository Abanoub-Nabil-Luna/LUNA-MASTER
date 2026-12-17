package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ShareTargetModelTest {

    private val s = ShareTargetModel()

    @Test
    fun textAccepted() {
        val v = s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.TEXT, 0, 100))
        assertTrue(v.accept)
        assertEquals(ShareTargetModel.Route.ACTIVE_CHAT, v.route)
    }

    @Test
    fun textRejected() {
        assertFalse(s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.TEXT, 0, 0)).accept)
        assertFalse(s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.TEXT, 0, 5000)).accept)
    }

    @Test
    fun imageAcceptedWithLimit() {
        assertTrue(s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.IMAGE, 1024, 0)).accept)
        val big = s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.IMAGE, 21L * 1024 * 1024, 0))
        assertFalse(big.accept)
        assertTrue(big.reason.contains("أكبر"))
    }

    @Test
    fun fileGoesToPicker() {
        val v = s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.FILE, 1024, 0))
        assertTrue(v.accept)
        assertEquals(ShareTargetModel.Route.PICKER, v.route)
    }

    @Test
    fun invalidSizes() {
        assertFalse(s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.IMAGE, 0, 0)).accept)
        assertFalse(s.evaluate(ShareTargetModel.Incoming(ShareTargetModel.Kind.FILE, -5, 0)).accept)
    }

    @Test
    fun limitsTextReadable() {
        assertTrue(s.limitsText().contains("م.ب"))
    }
}

class IncomingShareQueueTest {

    @Test
    fun fifo() {
        val q = IncomingShareQueue()
        q.enqueue("a", "TEXT", "hello", 1)
        q.enqueue("b", "IMAGE", "content://x", 2)
        assertEquals("a", q.peek()?.id)
        assertEquals("a", q.pop()?.id)
        assertEquals("b", q.pop()?.id)
        assertNull(q.pop())
    }

    @Test
    fun duplicateIdRejected() {
        val q = IncomingShareQueue()
        assertTrue(q.enqueue("a", "TEXT", "x", 1))
        assertFalse(q.enqueue("a", "TEXT", "y", 2))
    }

    @Test
    fun capEnforced() {
        val q = IncomingShareQueue(maxItems = 2)
        q.enqueue("a", "T", "1", 1)
        q.enqueue("b", "T", "2", 2)
        assertFalse(q.enqueue("c", "T", "3", 3))
    }

    @Test
    fun removeAndClear() {
        val q = IncomingShareQueue()
        q.enqueue("a", "T", "1", 1)
        q.enqueue("b", "I", "2", 2)
        assertTrue(q.remove("a"))
        assertFalse(q.remove("a"))
        assertEquals(listOf("I"), q.kinds())
        q.clear()
        assertEquals(0, q.size())
    }

    @Test
    fun blankRejected() {
        val q = IncomingShareQueue()
        assertFalse(q.enqueue("", "T", "x", 1))
        assertFalse(q.enqueue("a", "", "x", 1))
        assertFalse(q.enqueue("a", "T", "", 1))
    }
}
