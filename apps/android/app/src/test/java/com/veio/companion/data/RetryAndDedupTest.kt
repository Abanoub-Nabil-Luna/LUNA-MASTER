package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات ميزانية إعادة المحاولة ومزيل تكرار الإشعارات (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*RetryBudget*" --tests "*NotificationDeduplicator*"
 */
class RetryBudgetTest {

    private class FakeClock {
        var now: Long = 10_000_000L
        fun tick(ms: Long) { now += ms }
    }

    private fun budget(clock: FakeClock, capacity: Int = 3, perMinute: Double = 6.0): RetryBudget {
        return RetryBudget(capacity, perMinute, clock = { clock.now })
    }

    @Test
    fun spendsUntilCapacityExhausted() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 3)
        assertTrue(b.trySpend())
        assertTrue(b.trySpend())
        assertTrue(b.trySpend())
        assertFalse(b.trySpend())
        assertEquals(0, b.available())
    }

    @Test
    fun refillsOverTime() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 3, perMinute = 6.0)
        repeat(3) { b.trySpend() }
        assertFalse(b.trySpend())
        clock.tick(10_000) // 10 ثوانٍ = 1 رمز عند 6/دقيقة
        assertEquals(1, b.available())
        assertTrue(b.trySpend())
    }

    @Test
    fun neverExceedsCapacity() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 2, perMinute = 60.0)
        clock.tick(5 * 60_000L) // 5 دقائق تكفي لـ5 رموز لكن السعة 2
        assertEquals(2, b.available())
    }

    @Test
    fun rejectsSpendLargerThanCapacity() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 2)
        assertFalse(b.trySpend(3))
        assertTrue(b.trySpend(2))
    }

    @Test
    fun fractionalRefillAccumulates() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 1, perMinute = 6.0) // رمز كل 10 ثوانٍ
        assertTrue(b.trySpend())
        clock.tick(3_000)
        assertEquals(0, b.available())
        clock.tick(3_000)
        assertEquals(0, b.available())
        clock.tick(3_000)
        assertEquals(0, b.available())
        clock.tick(1_000)
        assertEquals(1, b.available())
    }

    @Test
    fun resetRestoresFullBudget() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 2)
        repeat(2) { b.trySpend() }
        b.reset()
        assertTrue(b.trySpend())
        assertTrue(b.trySpend())
    }

    @Test
    fun snapshotReflectsState() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 4)
        b.trySpend()
        val snap = b.snapshot()
        assertEquals(4, snap.capacity)
        assertEquals(3.0, snap.available, 0.0001)
    }

    @Test
    fun exhaustedReportsTrueWhenEmpty() {
        val clock = FakeClock()
        val b = budget(clock, capacity = 1)
        assertTrue(b.trySpend())
        assertTrue(b.exhausted())
    }

    @Test
    fun invalidConfigRejected() {
        for (pair in listOf(0 to 1.0, -1 to 1.0, 1 to 0.0, 1 to -0.5)) {
            var threw = false
            try { RetryBudget(pair.first, pair.second) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض إعداد غير منطقي", threw)
        }
    }
}

class NotificationDeduplicatorTest {

    private class FakeClock {
        var now: Long = 5_000_000L
        fun tick(ms: Long) { now += ms }
    }

    private fun dedup(clock: FakeClock, window: Long = 120_000L, capacity: Int = 4): NotificationDeduplicator {
        return NotificationDeduplicator(windowMs = window, capacity = capacity, clock = { clock.now })
    }

    @Test
    fun firstNoticeIsNotDuplicate() {
        val clock = FakeClock()
        val d = dedup(clock)
        assertFalse(d.isDuplicate("موعد الدراسة", "مراجعة رياضيات", "calendar"))
    }

    @Test
    fun sameContentWithinWindowIsDuplicate() {
        val clock = FakeClock()
        val d = dedup(clock)
        assertFalse(d.isDuplicate("موعد", "تفاصيل", "calendar"))
        clock.tick(1_000)
        assertTrue(d.isDuplicate("موعد", "تفاصيل", "calendar"))
    }

    @Test
    fun sameContentAfterWindowPasses() {
        val clock = FakeClock()
        val d = dedup(clock, window = 60_000L)
        assertFalse(d.isDuplicate("أ", "ب", "ج"))
        clock.tick(60_001)
        assertFalse(d.isDuplicate("أ", "ب", "ج"))
    }

    @Test
    fun differentContentIsNotDuplicate() {
        val clock = FakeClock()
        val d = dedup(clock)
        assertFalse(d.isDuplicate("أ", "ب", "ج"))
        assertFalse(d.isDuplicate("أ", "ب", "دراسة"))
    }

    @Test
    fun whitespaceNormalizedInFingerprint() {
        val clock = FakeClock()
        val d = dedup(clock)
        assertFalse(d.isDuplicate("عنوان  متعدد   المسافات"))
        assertTrue(d.isDuplicate("عنوان متعدد المسافات"))
    }

    @Test
    fun fingerprintIsStableAndDistinct() {
        val d = NotificationDeduplicator()
        val a = d.fingerprint("x", "y", "z")
        assertEquals(a, d.fingerprint("x", "y", "z"))
        assertFalse(a == d.fingerprint("x", "y", "w"))
        assertEquals(64, a.length)
    }

    @Test
    fun lruEvictsOldestBeyondCapacity() {
        val clock = FakeClock()
        val d = dedup(clock, capacity = 2)
        d.record(d.fingerprint("أ"))
        d.record(d.fingerprint("ب"))
        d.record(d.fingerprint("ج")) // يطرد "أ"
        assertEquals(2, d.size())
        assertFalse(d.seenWithinWindow(d.fingerprint("أ")))
        assertTrue(d.seenWithinWindow(d.fingerprint("ج")))
    }

    @Test
    fun reRecordingRefreshesRecency() {
        val clock = FakeClock()
        val d = dedup(clock, capacity = 2, window = 100_000L)
        val fa = d.fingerprint("أ")
        val fb = d.fingerprint("ب")
        d.record(fa)
        d.record(fb)
        d.record(fa) // "أ" تصبح الأحدث؛ "ب" الأقدم
        d.record(d.fingerprint("ج")) // يطرد "ب"
        assertTrue(d.seenWithinWindow(fa))
        assertFalse(d.seenWithinWindow(fb))
    }

    @Test
    fun expiredEntriesDoNotCountTowardSize() {
        val clock = FakeClock()
        val d = dedup(clock, window = 10_000L)
        d.record(d.fingerprint("أ"))
        clock.tick(11_000)
        assertEquals(0, d.size())
    }

    @Test
    fun clearEmptiesEverything() {
        val clock = FakeClock()
        val d = dedup(clock)
        d.record(d.fingerprint("أ"))
        d.clear()
        assertEquals(0, d.size())
        assertFalse(d.seenWithinWindow(d.fingerprint("أ")))
    }

    @Test
    fun invalidConfigRejected() {
        val cases = listOf(
            Triple(0L, 4, 0), Triple(-1L, 4, 0), Triple(1_000L, 0, 0)
        )
        for (c in cases) {
            var threw = false
            try { NotificationDeduplicator(windowMs = c.first, capacity = c.second) }
            catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض إعداد غير منطقي", threw)
        }
    }
}
