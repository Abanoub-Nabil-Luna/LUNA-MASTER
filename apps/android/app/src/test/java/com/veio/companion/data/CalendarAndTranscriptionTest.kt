package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncWindowCalendarTest {

    @Test
    fun defaultWindowAllowsWorkingHours() {
        val c = SyncWindowCalendar()
        assertTrue(c.decide(hourOfDay = 10, dayOfWeek = 2).allowed)
        assertTrue(c.decide(hourOfDay = 22, dayOfWeek = 2).allowed)
    }

    @Test
    fun nightHoursBlocked() {
        val c = SyncWindowCalendar()
        val d1 = c.decide(hourOfDay = 3, dayOfWeek = 2)
        assertTrue(!d1.allowed)
        assertEquals("خارج نافذة النشاط", d1.reason)
        val d2 = c.decide(hourOfDay = 23, dayOfWeek = 2)
        assertTrue(!d2.allowed)
    }

    @Test
    fun waitTimeComputedToMorning() {
        val c = SyncWindowCalendar(activeFromHour = 8)
        val d = c.decide(hourOfDay = 3, dayOfWeek = 2)
        assertEquals(300L, d.nextAllowedInMinutes) // 5 ساعات
        val d2 = c.decide(hourOfDay = 23, dayOfWeek = 2)
        assertEquals(9 * 60L, d2.nextAllowedInMinutes) // حتى 8 صباحًا
    }

    @Test
    fun exemptDayBlockedWithNextDayWait() {
        val c = SyncWindowCalendar(exemptDays = setOf(5))
        val d = c.decide(hourOfDay = 12, dayOfWeek = 5)
        assertTrue(!d.allowed)
        assertTrue(d.reason.contains("إجازة"))
        assertTrue(d.nextAllowedInMinutes!! > 0)
    }

    @Test
    fun windowTooShortFlagsBulk() {
        assertTrue(SyncWindowCalendar(activeFromHour = 10, activeToHour = 11).windowTooShortForBulk())
        assertTrue(!SyncWindowCalendar().windowTooShortForBulk())
    }

    @Test
    fun describeFormatsArabic() {
        val c = SyncWindowCalendar(exemptDays = setOf(5, 6))
        val s = c.describe()
        assertTrue(s.contains("8:00"))
        assertTrue(s.contains("23:00"))
        assertTrue(s.contains("إجازة"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidHourRejected() {
        SyncWindowCalendar(activeFromHour = 24)
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidExemptDayRejected() {
        SyncWindowCalendar(exemptDays = setOf(7))
    }
}

class VoiceTranscriptionQueueTest {

    @Test
    fun enqueueValidEntry() {
        val q = VoiceTranscriptionQueue()
        assertNull(q.enqueue("a", "مسودة1", 30_000))
        assertEquals(1, q.pending().size)
    }

    @Test
    fun overTenMinutesRejected() {
        val q = VoiceTranscriptionQueue()
        val err = q.enqueue("a", "مسودة", 601_000)
        assertEquals("المسودة أطول من الحد (10 دقائق)", err)
        assertEquals(0, q.size())
    }

    @Test
    fun nonPositiveDurationRejected() {
        val q = VoiceTranscriptionQueue()
        assertEquals("مدة غير صالحة", q.enqueue("a", "م", 0))
        assertEquals("مدة غير صالحة", q.enqueue("b", "م", -5))
    }

    @Test
    fun duplicateIdRejected() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000)
        assertEquals("عنصر مكرر", q.enqueue("a", "م", 1000))
    }

    @Test
    fun lifecyclePendingToDone() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000)
        assertTrue(q.markDone("a", 250))
        assertEquals(0, q.pending().size)
        assertEquals(1, q.done().size)
        assertEquals(250, q.done()[0].transcriptChars)
    }

    @Test
    fun lifecyclePendingToFailedToRetry() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000)
        assertTrue(q.markFailed("a", "خطأ في المحرك"))
        assertEquals(1, q.failed().size)
        assertEquals(1, q.retryFailed())
        assertEquals(1, q.pending().size)
        assertTrue(q.failed().isEmpty())
    }

    @Test
    fun cannotDoubleComplete() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000)
        assertTrue(q.markDone("a", 10))
        assertTrue(!q.markDone("a", 20))
        assertTrue(!q.markFailed("a", "x"))
        assertEquals(10, q.done()[0].transcriptChars)
    }

    @Test
    fun failureReasonTruncated() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000)
        q.markFailed("a", "س".repeat(500))
        assertEquals(200, q.failed()[0].failureReason!!.length)
    }

    @Test
    fun trimEvictsOldestDoneFirst() {
        val q = VoiceTranscriptionQueue(maxEntries = 2)
        q.enqueue("a", "م1", 1000)
        q.enqueue("b", "م2", 1000)
        q.markDone("a", 5)
        q.enqueue("c", "م3", 1000) // يهجر "a" المكتمل
        assertEquals(2, q.size())
        assertTrue(q.all().none { it.id == "a" })
        assertTrue(q.all().any { it.id == "b" })
    }

    @Test
    fun trimEvictsOldestPendingWhenNoDone() {
        val q = VoiceTranscriptionQueue(maxEntries = 2)
        q.enqueue("a", "م1", 1000)
        q.enqueue("b", "م2", 1000)
        q.enqueue("c", "م3", 1000)
        assertEquals(2, q.size())
        assertTrue(q.all().none { it.id == "a" })
    }

    @Test
    fun clearDoneReturnsCount() {
        val q = VoiceTranscriptionQueue()
        q.enqueue("a", "م", 1000); q.markDone("a", 5)
        q.enqueue("b", "م", 1000); q.markDone("b", 5)
        q.enqueue("c", "م", 1000)
        assertEquals(2, q.clearDone())
        assertEquals(1, q.size())
    }
}
