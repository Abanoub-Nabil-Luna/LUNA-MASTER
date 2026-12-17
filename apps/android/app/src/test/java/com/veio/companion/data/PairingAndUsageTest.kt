package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات إدخال كود الإقران وعدّاد الاستهلاك (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*PairingCodeEntry*" --tests "*DataUsageMeter*"
 */
class PairingAndUsageTest {

    private class FakeClock {
        var now: Long = 1_000_000L
        fun tick(ms: Long) { now += ms }
    }

    // ---------- PairingCodeEntry ----------

    @Test
    fun normalizeUppercaseAndStripsSeparators() {
        assertEquals("AB23CD", PairingCodeEntry.normalize("ab-23 cd"))
        assertEquals("AB23CD", PairingCodeEntry.normalize("  AB 23 CD  "))
        assertEquals("AB23CD", PairingCodeEntry.normalize("ab23cd"))
    }

    @Test
    fun validCodesPassNormalizeAndValidate() {
        assertTrue(PairingCodeEntry.isValidNormalized("AB23CD"))
        assertTrue(PairingCodeEntry.isValidNormalized("ZZZZ99"))
        assertTrue(!PairingCodeEntry.isValidNormalized("AB23C"))     // 5
        assertTrue(!PairingCodeEntry.isValidNormalized("AB23CD1"))   // 7
        assertTrue(!PairingCodeEntry.isValidNormalized("ABI23C"))    // I ممنوعة
        assertTrue(!PairingCodeEntry.isValidNormalized("AB023C"))    // 0 ممنوعة
    }

    @Test
    fun goodCodeAcceptedOnce() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        assertEquals("AB23CD", entry.submit("ab-23 cd"))
        entry.markConsumed("AB23CD")
        assertNull("الكود نفسه لا يعاد استخدامه", entry.submit("AB23CD"))
        assertEquals("XY77WQ", entry.submit("xy77wq")) // كود جديد يعمل
    }

    @Test
    fun badInputCountsTowardLock() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        assertNull(entry.submit("!!!"))
        assertNull(entry.submit("ABC"))
        assertNull(entry.submit("ABI23C")) // حرف ممنوع
        assertEquals(3, entry.lockState().failures)
    }

    @Test
    fun threeFailuresLockForCooldown() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        repeat(3) { assertNull(entry.submit("bad")) }
        val locked = entry.lockState()
        assertTrue(locked.locked)
        assertEquals(30_000L, locked.remainingMs)
        // حتى كود صحيح مرفوض أثناء القفل.
        assertNull(entry.submit("AB23CD"))
        clock.tick(30_000L)
        assertFalse(entry.lockState().locked)
        assertEquals("AB23CD", entry.submit("AB23CD"))
    }

    @Test
    fun lockResetsAfterCooldownWithFreshFailures() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        repeat(3) { entry.submit("bad") }
        clock.tick(30_001)
        assertEquals(0, entry.lockState().failures)
        assertNull(entry.submit("bad"))
        assertEquals(1, entry.lockState().failures)
    }

    @Test
    fun resetClearsEverything() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        repeat(2) { entry.submit("bad") }
        entry.markConsumed("AB23CD")
        entry.reset()
        assertEquals(0, entry.lockState().failures)
        assertFalse(entry.lockState().locked)
        assertEquals("AB23CD", entry.submit("AB23CD"))
    }

    @Test
    fun goodSubmissionResetsFailureCounter() {
        val clock = FakeClock()
        val entry = PairingCodeEntry(clock = { clock.now })
        assertNull(entry.submit("bad"))
        assertNull(entry.submit("bad"))
        assertEquals("AB23CD", entry.submit("AB23CD"))
        assertEquals(0, entry.lockState().failures)
        // فشلان جديدان لا يقفلان (العد بدأ من جديد).
        assertNull(entry.submit("bad"))
        assertNull(entry.submit("bad"))
        assertFalse(entry.lockState().locked)
    }

    // ---------- DataUsageMeter ----------

    @Test
    fun recordAccumulatesPerDay() {
        val meter = DataUsageMeter()
        meter.record(100, 500)
        meter.record(100, 300)
        assertEquals(800L, meter.dayTotal(100))
        assertEquals(0L, meter.dayTotal(101))
    }

    @Test
    fun windowTotalSums30Days() {
        val meter = DataUsageMeter()
        meter.record(70, 100)
        meter.record(95, 200)
        meter.record(100, 400)
        assertEquals(700L, meter.windowTotal(100))
    }

    @Test
    fun overMonthlyLimitThreshold() {
        val meter = DataUsageMeter()
        // 20MB حد المستخدم؛ نضخ 20MB + 1 بايت.
        meter.record(100, 20L * 1024 * 1024 + 1)
        assertTrue(meter.overMonthlyLimit(100, 20))
        // أقل بقليل: ليس تجاوزًا.
        val tight = DataUsageMeter()
        tight.record(100, 20L * 1024 * 1024)
        assertFalse(tight.overMonthlyLimit(100, 20))
    }

    @Test
    fun oldDaysEvictedBeyondWindow() {
        val meter = DataUsageMeter(windowDays = 7)
        meter.record(0, 1000)
        meter.record(10, 500) // يطرد يوم 0 (10-7 = 3 cutoff)
        assertEquals(0L, meter.windowTotal(10) - 500L)
        assertEquals(500L, meter.windowTotal(10))
    }

    @Test
    fun dailyAverageDividesByWindow() {
        val meter = DataUsageMeter(windowDays = 10)
        meter.record(10, 1000)
        assertEquals(100L, meter.dailyAverage(10))
    }

    @Test
    fun activeDaysCountOnlyNonZero() {
        val meter = DataUsageMeter(windowDays = 5)
        meter.record(10, 100)
        meter.record(12, 200)
        assertEquals(2, meter.activeDays(12))
    }

    @Test
    fun negativeBytesRejected() {
        var threw = false
        try { DataUsageMeter().record(0, -1) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun windowBoundsEnforced() {
        for (bad in listOf(0, -1, 366)) {
            var threw = false
            try { DataUsageMeter(windowDays = bad) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض نافذة " + bad, threw)
        }
    }

    @Test
    fun resetClearsAll() {
        val meter = DataUsageMeter()
        meter.record(5, 100)
        meter.reset()
        assertEquals(0L, meter.dayTotal(5))
    }
}
