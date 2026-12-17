package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class InAppNotificationCenterTest {

    @Test
    fun postAndUnread() {
        val c = InAppNotificationCenter()
        c.post("n1", "msg", "رسالة جديدة", 100)
        c.post("n2", "att", "انتهى رفع ملف", 200)
        assertEquals(2, c.unread().size)
        assertEquals("n2", c.unread()[0].id) // الأحدث أولًا
    }

    @Test
    fun groupingReplacesLast() {
        val c = InAppNotificationCenter(groupWindowMs = 1000)
        c.post("n1", "msg", "رسالة", 100)
        c.post("n2", "msg", "رسالة", 500)
        assertEquals(1, c.size()) // دُمجت
        assertEquals("n2", c.all()[0].id)
        assertFalse(c.all()[0].read)
    }

    @Test
    fun farApartNotGrouped() {
        val c = InAppNotificationCenter(groupWindowMs = 1000)
        c.post("n1", "msg", "رسالة", 100)
        c.post("n2", "msg", "رسالة", 5000)
        assertEquals(2, c.size())
    }

    @Test
    fun markRead() {
        val c = InAppNotificationCenter()
        c.post("n1", "msg", "رسالة", 100)
        c.post("n2", "msg", "أخرى", 5000)
        assertTrue(c.markRead("n1"))
        assertEquals(1, c.unread().size)
        assertEquals(1, c.markAllRead())
        assertEquals(0, c.unread().size)
        assertFalse(c.markRead("ghost"))
    }

    @Test
    fun capEvictsOldest() {
        val c = InAppNotificationCenter(maxItems = 2)
        c.post("n1", "a", "1", 100)
        c.post("n2", "a", "2", 200)
        c.post("n3", "a", "3", 300)
        assertEquals(2, c.size())
        assertEquals(listOf("n2", "n3"), c.all().map { it.id })
    }

    @Test
    fun duplicateIdRejected() {
        val c = InAppNotificationCenter()
        assertTrue(c.post("n1", "a", "نص", 100))
        assertFalse(c.post("n1", "a", "نص", 200))
    }
}

class NoticeGrouperTest {

    private val g = NoticeGrouper(summaryThreshold = 3)

    private fun n(id: String, kind: String, at: Long) =
        InAppNotificationCenter.Notice(id, kind, "نص " + id, at)

    @Test
    fun groupsByKindSortedLatest() {
        val groups = g.group(listOf(n("1", "msg", 100), n("2", "att", 300), n("3", "msg", 200)))
        assertEquals(listOf("att", "msg"), groups.map { it.kind }) // الأحدث فئة أولًا
        val msg = groups.first { it.kind == "msg" }
        assertEquals(2, msg.count)
        assertEquals("نص 3", msg.latestText)
    }

    @Test
    fun displayMode() {
        val group3 = NoticeGrouper.Group("msg", 3, "نص", 100)
        val group2 = NoticeGrouper.Group("att", 2, "نص", 100)
        assertTrue(g.displayMode(group3).startsWith("ملخص"))
        assertEquals("بنود", g.displayMode(group2))
        assertTrue(g.needsSummary(3))
        assertFalse(g.needsSummary(2))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badThresholdThrows() {
        NoticeGrouper(summaryThreshold = 1)
    }
}
