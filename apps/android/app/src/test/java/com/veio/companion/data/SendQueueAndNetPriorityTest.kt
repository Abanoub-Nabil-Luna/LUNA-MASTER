package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SendQueueModelTest {

    @Test
    fun urgentFirst() {
        val q = SendQueueModel()
        q.enqueue("a", "عادي")
        q.enqueue("b", "عاجل", urgent = true)
        q.enqueue("c", "عادي")
        val ready = q.ready(connected = true)
        assertEquals(listOf("b", "a", "c"), ready.map { it.id })
        assertEquals(1, q.urgentCount())
    }

    @Test
    fun offlineEmpty() {
        val q = SendQueueModel()
        q.enqueue("a", "نص")
        assertTrue(q.ready(connected = false).isEmpty())
        assertEquals(1, q.size())
    }

    @Test
    fun failureDropsAtMax() {
        val q = SendQueueModel(maxAttempts = 3)
        q.enqueue("a", "نص")
        assertTrue(q.markFailed("a"))
        assertTrue(q.markFailed("a"))
        assertFalse(q.markFailed("a")) // أُسقط
        assertEquals(0, q.size())
        assertFalse(q.markFailed("a"))
    }

    @Test
    fun duplicateAndBlankRejected() {
        val q = SendQueueModel()
        assertTrue(q.enqueue("a", "نص"))
        assertFalse(q.enqueue("a", "آخر"))
        assertFalse(q.enqueue("b", ""))
        assertFalse(q.enqueue("", "نص"))
    }

    @Test
    fun markSentRemoves() {
        val q = SendQueueModel()
        q.enqueue("a", "نص")
        assertTrue(q.markSent("a"))
        assertFalse(q.markSent("a"))
        assertEquals(0, q.size())
    }
}

class NetworkPrioritySchedulerTest {

    @Test
    fun weightOrderRespected() {
        val s = NetworkPriorityScheduler()
        val order = s.suggestOrder()
        assertEquals(NetworkPriorityScheduler.Op.URGENT_SYNC, order[0])
        assertEquals(NetworkPriorityScheduler.Op.OPTIMIZATION, order.last())
    }

    @Test
    fun fairnessWithinWeight() {
        val s = NetworkPriorityScheduler()
        repeat(5) { s.record(NetworkPriorityScheduler.Op.MESSAGE) }
        repeat(1) { s.record(NetworkPriorityScheduler.Op.ATTACHMENT) }
        val order = s.suggestOrder()
        // مرفق استُخدم أقل: يتقدم على الرسائل رغم ثقل الرسائل
        assertTrue(order.indexOf(NetworkPriorityScheduler.Op.ATTACHMENT) < order.indexOf(NetworkPriorityScheduler.Op.MESSAGE))
    }

    @Test
    fun optimizationsAllowed() {
        val s = NetworkPriorityScheduler()
        assertTrue(s.optimizationsAllowed(5))
        repeat(12) { s.record(NetworkPriorityScheduler.Op.MESSAGE) }
        assertFalse(s.optimizationsAllowed(12))
    }

    @Test
    fun reset() {
        val s = NetworkPriorityScheduler()
        s.record(NetworkPriorityScheduler.Op.MESSAGE)
        s.reset()
        assertEquals(0, s.usage(NetworkPriorityScheduler.Op.MESSAGE))
    }
}
