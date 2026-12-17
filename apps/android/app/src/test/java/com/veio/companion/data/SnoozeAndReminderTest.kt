package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationSnoozeModelTest {

    @Test
    fun snoozeAndDue() {
        val m = NotificationSnoozeModel()
        m.snooze("n1", 0, NotificationSnoozeModel.Duration.M15)
        assertEquals(0, m.due(10 * 60_000).size)
        assertEquals(listOf("n1"), m.due(15 * 60_000))
        assertEquals(1, m.clearDue(16 * 60_000))
        assertEquals(0, m.size())
    }

    @Test
    fun tomorrowIsLonger() {
        val m = NotificationSnoozeModel()
        val s = m.snooze("n2", 0, NotificationSnoozeModel.Duration.TOMORROW)
        assertEquals(24 * 60 * 60_000L, s!!.wakeAtMs)
        assertNull(m.due(23 * 60 * 60_000).firstOrNull())
    }

    @Test
    fun blankRejected() {
        val m = NotificationSnoozeModel()
        assertNull(m.snooze("", 0, NotificationSnoozeModel.Duration.H1))
    }

    @Test
    fun cancelRemoves() {
        val m = NotificationSnoozeModel()
        m.snooze("n1", 0, NotificationSnoozeModel.Duration.H1)
        assertTrue(m.cancel("n1"))
        assertFalse(m.cancel("n1"))
        assertNull(m.wakeAt("n1"))
    }
}

class ReminderSchedulerTest {

    private val s = ReminderScheduler(minIntervalMs = 5 * 60_000L)

    @Test
    fun addRejectsSmallInterval() {
        assertFalse(s.add("r1", "شرب ماء", 60_000, 0, true))
        assertTrue(s.add("r1", "شرب ماء", 5 * 60_000, 0, true))
        assertEquals(1, s.activeCount())
    }

    @Test
    fun addRejectsBlank() {
        assertFalse(s.add("", "عنوان", 10 * 60_000, 0, true))
        assertFalse(s.add("r1", "", 10 * 60_000, 0, true))
    }

    @Test
    fun dueAndRescheduleRepeat() {
        s.add("r1", "تنبيه", 10 * 60_000, 0, true)
        assertEquals(1, s.dueAt(10 * 60_000).size)
        assertTrue(s.reschedule("r1", 10 * 60_000))
        assertEquals(0, s.dueAt(15 * 60_000).size)
        assertEquals(1, s.dueAt(20 * 60_000).size)
    }

    @Test
    fun oneShotRemovedAfterFire() {
        s.add("r1", "مرة واحدة", 5 * 60_000, 0, false)
        assertTrue(s.reschedule("r1", 5 * 60_000))
        assertEquals(0, s.activeCount())
    }

    @Test
    fun rescheduleUnknownFails() {
        assertFalse(s.reschedule("ghost", 1))
    }

    @Test
    fun maxActiveCap() {
        val small = ReminderScheduler(maxActive = 2)
        assertTrue(small.add("a", "t", 10 * 60_000, 0, false))
        assertTrue(small.add("b", "t", 10 * 60_000, 0, false))
        assertFalse(small.add("c", "t", 10 * 60_000, 0, false))
        assertTrue(small.add("a", "t", 10 * 60_000, 0, false)) // تحديث موجود مسموح
    }
}
