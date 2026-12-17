package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات مجدول المزامنة الخلفية (نظام #21) — JVM خالص بلا جهاز ولا بطارية.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*SyncScheduler*"
 */
class SyncSchedulerTest {

    private class FakeClock {
        var now: Long = 1_700_000_000_000L
        fun tick(ms: Long) { now += ms }
    }

    private fun scheduler(clock: FakeClock, jitterValue: Long = 0L, tweak: (SyncScheduler.Config) -> SyncScheduler.Config = { it }): SyncScheduler {
        val config = tweak(SyncScheduler.Config())
        return SyncScheduler(config, clock = { clock.now }, jitter = { jitterValue })
    }

    // ---------- القرار الأساسي ----------

    @Test
    fun firstDecisionSyncsNowOnHealthyBattery() {
        val clock = FakeClock()
        val s = scheduler(clock)
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, hourOfDayLocal = 14)
        assertEquals(SyncScheduler.Decision.SyncNow(5 * 60_000L), d)
    }

    @Test
    fun afterSuccessNextDecisionWaits() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.decide(SyncScheduler.BatteryState.HEALTHY, 14)
        s.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, 14)
        assertTrue(d is SyncScheduler.Decision.Wait)
        assertEquals(SyncScheduler.Decision.Reason.BACKOFF, (d as SyncScheduler.Decision.Wait).reason)
    }

    @Test
    fun waitClearsWhenClockPassesInterval() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        clock.tick(5 * 60_000L + 1)
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, 14)
        assertTrue(d is SyncScheduler.Decision.SyncNow)
    }

    // ---------- البطارية ----------

    @Test
    fun lowBatteryWithoutChargerTriplesInterval() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.decide(SyncScheduler.BatteryState.LOW, 14)
        s.onSyncSuccess(SyncScheduler.BatteryState.LOW)
        assertEquals(15 * 60_000L, s.currentInterval(SyncScheduler.BatteryState.LOW))
    }

    @Test
    fun lowBatteryButChargingKeepsBaseInterval() {
        val clock = FakeClock()
        val s = scheduler(clock)
        val charging = SyncScheduler.BatteryState(15, charging = true, powerSaver = false)
        s.onSyncSuccess(charging)
        assertEquals(5 * 60_000L, s.currentInterval(charging))
    }

    @Test
    fun powerSaverMultipliesOnTop() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.onSyncSuccess(SyncScheduler.BatteryState.SAVER)
        // 50% بلا شاحن > 20% لا مضاعف بطارية؛ وضع التوفير ×4.
        assertEquals(20 * 60_000L, s.currentInterval(SyncScheduler.BatteryState.SAVER))
    }

    @Test
    fun combinedLowAndSaverCapsAtMaxInterval() {
        val clock = FakeClock()
        val s = scheduler(clock)
        val brutal = SyncScheduler.BatteryState(10, charging = false, powerSaver = true)
        s.onSyncSuccess(brutal)
        // 5m × 3 × 4 = 60m = السقف بالضبط.
        assertEquals(60 * 60_000L, s.currentInterval(brutal))
    }

    @Test
    fun intervalNeverExceedsMax() {
        val clock = FakeClock()
        val s = scheduler(clock, tweak = { it.copy(baseIntervalMs = 30 * 60_000L, maxIntervalMs = 45 * 60_000L) })
        val brutal = SyncScheduler.BatteryState(10, charging = false, powerSaver = true)
        s.onSyncSuccess(brutal)
        assertEquals(45 * 60_000L, s.currentInterval(brutal))
    }

    // ---------- التراجع ----------

    @Test
    fun failuresBackOffExponentially() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.onSyncFailure()
        // بعد فشل واحد: الانتظار المسموح = الفترة المضاعفة (10 دقائق) من لحظة الفشل.
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, 14)
        assertTrue(d is SyncScheduler.Decision.Wait)
        assertEquals(clock.now + 10 * 60_000L, (d as SyncScheduler.Decision.Wait).untilMs)
        clock.tick(10 * 60_000L)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 14) is SyncScheduler.Decision.SyncNow)
    }

    @Test
    fun backoffAccumulatesToCap() {
        val clock = FakeClock()
        val s = scheduler(clock)
        repeat(6) { s.onSyncFailure() }
        // التراجع يتشبع عند السقف 60 دقيقة مهما تكرر الفشل.
        repeat(6) { s.onSyncFailure() }
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, 14)
        assertTrue(d is SyncScheduler.Decision.Wait)
        // متبقٍ حتى السماح ≈ الفترة القصوى.
        val wait = d as SyncScheduler.Decision.Wait
        assertTrue(wait.untilMs - clock.now in 1..(60 * 60_000L + 1))
    }

    @Test
    fun successAfterFailureResetsTowardAdaptedBase() {
        val clock = FakeClock()
        val s = scheduler(clock)
        repeat(3) { s.onSyncFailure() }
        s.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        clock.tick(5 * 60_000L + 1)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 14) is SyncScheduler.Decision.SyncNow)
    }

    // ---------- نافذة الصمت ----------

    @Test
    fun quietWindowAtMidnightWaits() {
        val clock = FakeClock()
        val s = scheduler(clock, tweak = { it.copy(quietHalfWindowMs = 2 * 60 * 60_000L) })
        // 23:00 و02:00 داخل نافذة (منتصف الليل ± 2 ساعة)؛ 03:00 خارجة.
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 23) is SyncScheduler.Decision.Wait)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 1) is SyncScheduler.Decision.Wait)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 3) is SyncScheduler.Decision.SyncNow)
    }

    @Test
    fun quietWindowDisabledAllowsMidnight() {
        val clock = FakeClock()
        val s = scheduler(clock, tweak = { it.copy(skipQuietWindow = false) })
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 0) is SyncScheduler.Decision.SyncNow)
    }

    @Test
    fun quietReasonIsDistinct() {
        val clock = FakeClock()
        val s = scheduler(clock)
        val d = s.decide(SyncScheduler.BatteryState.HEALTHY, 23) as SyncScheduler.Decision.Wait
        assertEquals(SyncScheduler.Decision.Reason.QUIET_WINDOW, d.reason)
    }

    // ---------- jitter ----------

    @Test
    fun jitterAddsWithinRatio() {
        val clock = FakeClock()
        val s = scheduler(clock, jitterValue = 30_000L, tweak = { it.copy(jitterRatio = 0.1) })
        s.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        clock.tick(5 * 60_000L + 30_000L + 1)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 14) is SyncScheduler.Decision.SyncNow)
    }

    @Test
    fun zeroJitterIsExact() {
        val clock = FakeClock()
        val s = scheduler(clock)
        s.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        clock.tick(5 * 60_000L)
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 14) is SyncScheduler.Decision.SyncNow)
    }

    // ---------- إعادة الضبط والتحقق من الإعداد ----------

    @Test
    fun resetClearsBackoffAndWindow() {
        val clock = FakeClock()
        val s = scheduler(clock)
        repeat(4) { s.onSyncFailure() }
        s.reset()
        assertTrue(s.decide(SyncScheduler.BatteryState.HEALTHY, 14) is SyncScheduler.Decision.SyncNow)
    }

    @Test
    fun batteryPercentBoundsRejected() {
        val cases = listOf(-1, 101)
        for (percent in cases) {
            var threw = false
            try { SyncScheduler.BatteryState(percent, charging = false, powerSaver = false) }
            catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض نسبة بطارية $percent", threw)
        }
    }

    @Test
    fun configRejectsNonsense() {
        val cases = listOf(
            { c: SyncScheduler.Config -> c.copy(baseIntervalMs = 0) },
            { c: SyncScheduler.Config -> c.copy(baseIntervalMs = 100, maxIntervalMs = 50) },
            { c: SyncScheduler.Config -> c.copy(backoffFactor = 0.5) },
            { c: SyncScheduler.Config -> c.copy(lowBatteryPercent = 150) },
            { c: SyncScheduler.Config -> c.copy(jitterRatio = 0.9) }
        )
        for (tweak in cases) {
            var threw = false
            try { SyncScheduler.Config().let(tweak) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض الإعداد غير المنطقي", threw)
        }
    }
}
