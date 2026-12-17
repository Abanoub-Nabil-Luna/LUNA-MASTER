package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات مراقب صحة الاتصال (نظام #21) — JVM خالص بلا شبكة ولا جهاز.
 * الزمن كله محقون عبر عدّاد يدوي؛ لا Thread.sleep ولا جدران حائط.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*ConnectionHealthMonitor*"
 */
class ConnectionHealthMonitorTest {

    private class FakeClock {
        var now: Long = 1_000_000L
        fun tick(ms: Long) { now += ms }
    }

    private fun monitor(clock: FakeClock, tweak: (ConnectionHealthMonitor.Config) -> ConnectionHealthMonitor.Config = { it }): ConnectionHealthMonitor {
        val config = tweak(ConnectionHealthMonitor.Config())
        return ConnectionHealthMonitor(config, clock = { clock.now })
    }

    // ---------- الحالة الطبيعية ----------

    @Test
    fun startsClosedAndAllows() {
        val clock = FakeClock()
        val m = monitor(clock)
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
    }

    @Test
    fun successKeepsClosedAndSnapshotHealthy() {
        val clock = FakeClock()
        val m = monitor(clock)
        repeat(10) {
            assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
            m.recordSuccess()
            clock.tick(10)
        }
        val snap = m.snapshot()
        assertEquals(ConnectionHealthMonitor.State.CLOSED, snap.state)
        assertEquals(10, snap.windowSize)
        assertEquals(0, snap.failuresInWindow)
        assertEquals(1.0, snap.successRatio, 0.0001)
    }

    // ---------- الفتح على العتبة ----------

    @Test
    fun opensOnFailureThreshold() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(failureThreshold = 3, windowSize = 10) })
        repeat(3) { m.recordFailure(); clock.tick(5) }
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
        val verdict = m.permit()
        assertTrue(verdict is ConnectionHealthMonitor.Verdict.Reject)
        assertTrue((verdict as ConnectionHealthMonitor.Verdict.Reject).retryAfterMs > 0)
        assertEquals(ConnectionHealthMonitor.State.OPEN, verdict.state)
    }

    @Test
    fun mixedWindowBelowRatioStaysClosed() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(failureThreshold = 20, windowSize = 10, failureRatio = 0.5) })
        // 4 فشل و6 نجاح داخل نافذة كاملة: النسبة 0.4 < 0.5 تبقى مغلقة.
        repeat(4) { m.recordFailure(); clock.tick(1) }
        repeat(6) { m.recordSuccess(); clock.tick(1) }
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
    }

    @Test
    fun fullWindowHighRatioOpens() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(failureThreshold = 20, windowSize = 10, failureRatio = 0.5) })
        repeat(5) { m.recordFailure(); clock.tick(1) }
        repeat(5) { m.recordSuccess(); clock.tick(1) }
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
    }

    @Test
    fun partialWindowDoesNotOpenOnRatioAlone() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(failureThreshold = 20, windowSize = 10, failureRatio = 0.5) })
        // 9 فشل من 10 محتملة لكن النافذة غير ممتلئة ولا عتبة العدد تحققت (عتبة 20).
        repeat(9) { m.recordFailure(); clock.tick(1) }
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
    }

    // ---------- التبريد والبروب ----------

    @Test
    fun cooldownElapsesToHalfOpen() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 1_000) })
        repeat(5) { m.recordFailure() }
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
        clock.tick(999)
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
        clock.tick(1)
        assertEquals(ConnectionHealthMonitor.State.HALF_OPEN, m.current())
    }

    @Test
    fun rejectCarriesRemainingCooldown() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 10_000) })
        repeat(5) { m.recordFailure() }
        clock.tick(4_000)
        val verdict = m.permit() as ConnectionHealthMonitor.Verdict.Reject
        assertEquals(6_000L, verdict.retryAfterMs)
    }

    @Test
    fun halfOpenAllowsSingleProbeOnly() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 100) })
        repeat(5) { m.recordFailure() }
        clock.tick(100)
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        val second = m.permit()
        assertTrue(second is ConnectionHealthMonitor.Verdict.Reject)
    }

    @Test
    fun successfulProbeClosesAndResets() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 100, failureThreshold = 3) })
        repeat(3) { m.recordFailure() }
        clock.tick(100)
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        m.recordSuccess()
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        // النافذة صُفّرت: 3 فشل جديدة مطلوبة للفتح من جديد.
        repeat(2) { m.recordFailure(); clock.tick(1) }
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
        m.recordFailure()
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
    }

    @Test
    fun failedProbeDoublesCooldownUpToCap() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 100, maxCooldownMs = 400) })
        repeat(5) { m.recordFailure() }
        clock.tick(100)
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        m.recordFailure() // بروب فاشل → تبريد مضاعف 200
        clock.tick(200)
        assertEquals(ConnectionHealthMonitor.State.HALF_OPEN, m.current())
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        m.recordFailure() // مضاعفة 400
        clock.tick(400)
        assertEquals(ConnectionHealthMonitor.State.HALF_OPEN, m.current())
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        m.recordFailure() // السقف يمنع التجاوز: يبقى 400
        clock.tick(400)
        assertEquals(ConnectionHealthMonitor.State.HALF_OPEN, m.current())
    }

    // ---------- الحالات المتأخرة ----------

    @Test
    fun lateSuccessWhileOpenDoesNotChangeState() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 1_000) })
        repeat(5) { m.recordFailure() }
        // نجاح متأخر (استجابة طلب قديم) وهو OPEN: لا يغير شيئًا.
        m.recordSuccess()
        assertEquals(ConnectionHealthMonitor.State.OPEN, m.current())
    }

    @Test
    fun lateFailureWhileOpenDoesNotDoubleCooldown() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 1_000, maxCooldownMs = 60_000) })
        repeat(5) { m.recordFailure() }
        val before = m.snapshot().currentCooldownMs
        m.recordFailure()
        assertEquals(before, m.snapshot().currentCooldownMs)
    }

    // ---------- النافذة المنزلقة ----------

    @Test
    fun windowSlidesOldFailuresOut() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(failureThreshold = 5, windowSize = 5) })
        repeat(4) { m.recordFailure(); clock.tick(1) }
        repeat(5) { m.recordSuccess(); clock.tick(1) } // تدفع الفشل خارج النافذة
        assertEquals(5, m.snapshot().windowSize)
        assertEquals(0, m.snapshot().failuresInWindow)
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
    }

    @Test
    fun configRejectsNonsense() {
        val cases = listOf(
            { c: ConnectionHealthMonitor.Config -> c.copy(windowSize = 0) },
            { c: ConnectionHealthMonitor.Config -> c.copy(failureThreshold = 0) },
            { c: ConnectionHealthMonitor.Config -> c.copy(failureRatio = 1.0) },
            { c: ConnectionHealthMonitor.Config -> c.copy(failureRatio = 0.0) },
            { c: ConnectionHealthMonitor.Config -> c.copy(cooldownMs = 0) },
            { c: ConnectionHealthMonitor.Config -> c.copy(maxCooldownMs = 100, cooldownMs = 200) }
        )
        for (tweak in cases) {
            var threw = false
            try { ConnectionHealthMonitor.Config().let(tweak) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض الإعداد غير المنطقي", threw)
        }
    }

    @Test
    fun emptyWindowSnapshotIsHealthy() {
        val clock = FakeClock()
        val m = monitor(clock)
        val snap = m.snapshot()
        assertEquals(0, snap.windowSize)
        assertEquals(1.0, snap.successRatio, 0.0001)
        assertEquals(0L, snap.cooldownRemainingMs)
    }

    @Test
    fun rejectionQuotaDoesNotBlockAfterRecovery() {
        val clock = FakeClock()
        val m = monitor(clock, { it.copy(cooldownMs = 50, failureThreshold = 2) })
        m.recordFailure(); m.recordFailure()
        assertTrue(m.permit() is ConnectionHealthMonitor.Verdict.Reject)
        clock.tick(50)
        assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit())
        m.recordSuccess()
        assertEquals(ConnectionHealthMonitor.State.CLOSED, m.current())
        repeat(20) { assertEquals(ConnectionHealthMonitor.Verdict.Allow, m.permit()); m.recordSuccess() }
    }
}
