package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات سياسة المزامنة الخلفية وبوابة الإشعارات والخنق (نظام #21).
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*BackgroundSyncPolicy*" --tests "*PushNotificationGate*" --tests "*BatteryAwareThrottle*"
 */
class SyncPolicyGateThrottleTest {

    private fun enabledSettings(): CompanionSettingsModel =
        CompanionSettingsModel.defaults().withNotificationsEnabled(true, acknowledged = true)

    // ---------- BackgroundSyncPolicy ----------

    @Test
    fun defaultSettingsSkipEverything() {
        val policy = BackgroundSyncPolicy()
        val input = BackgroundSyncPolicy.Input(
            CompanionSettingsModel.defaults(),
            SyncScheduler.BatteryState.HEALTHY, 14, 0
        )
        val verdict = policy.decide(input)
        assertEquals("background_sync_disabled", (verdict as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun enabledWithHealthyBatteryRunsWhenSchedulerAllows() {
        val policy = BackgroundSyncPolicy()
        val input = BackgroundSyncPolicy.Input(enabledSettings(), SyncScheduler.BatteryState.HEALTHY, 14, 0)
        assertTrue(policy.decide(input) is BackgroundSyncPolicy.Verdict.Run)
    }

    @Test
    fun powerSaverWithoutChargerSkips() {
        val policy = BackgroundSyncPolicy()
        val input = BackgroundSyncPolicy.Input(enabledSettings(), SyncScheduler.BatteryState.SAVER, 14, 0)
        assertEquals("power_saver", (policy.decide(input) as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun powerSaverWithChargerStillRuns() {
        val policy = BackgroundSyncPolicy()
        val charging = SyncScheduler.BatteryState(50, charging = true, powerSaver = true)
        val input = BackgroundSyncPolicy.Input(enabledSettings(), charging, 14, 0)
        assertTrue(policy.decide(input) is BackgroundSyncPolicy.Verdict.Run)
    }

    @Test
    fun batteryFloorSkips() {
        val policy = BackgroundSyncPolicy()
        val low = SyncScheduler.BatteryState(10, charging = false, powerSaver = false)
        val input = BackgroundSyncPolicy.Input(enabledSettings(), low, 14, 0)
        assertEquals("battery_floor", (policy.decide(input) as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun batteryFloorChargingStillRuns() {
        val policy = BackgroundSyncPolicy()
        val lowCharging = SyncScheduler.BatteryState(10, charging = true, powerSaver = false)
        val input = BackgroundSyncPolicy.Input(enabledSettings(), lowCharging, 14, 0)
        assertTrue(policy.decide(input) is BackgroundSyncPolicy.Verdict.Run)
    }

    @Test
    fun quietHoursSkip() {
        val policy = BackgroundSyncPolicy()
        val settings = enabledSettings().withQuietHours(true, 23, 7)
        val input = BackgroundSyncPolicy.Input(settings, SyncScheduler.BatteryState.HEALTHY, 2, 0)
        assertEquals("quiet_hours", (policy.decide(input) as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun failurePauseSkipsUntilLimit() {
        val policy = BackgroundSyncPolicy()
        val ok = BackgroundSyncPolicy.Input(enabledSettings(), SyncScheduler.BatteryState.HEALTHY, 14, 3)
        assertTrue(policy.decide(ok) is BackgroundSyncPolicy.Verdict.Run)
        val paused = BackgroundSyncPolicy.Input(enabledSettings(), SyncScheduler.BatteryState.HEALTHY, 14, 4)
        assertEquals("failure_pause", (policy.decide(paused) as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun schedulerWaitSkipsWithDistinctReason() {
        val scheduler = SyncScheduler()
        val policy = BackgroundSyncPolicy(scheduler = scheduler)
        // الجدول نفسه في وضع انتظار بعد نجاح مزامنة.
        scheduler.onSyncSuccess(SyncScheduler.BatteryState.HEALTHY)
        val input = BackgroundSyncPolicy.Input(enabledSettings(), SyncScheduler.BatteryState.HEALTHY, 14, 0)
        assertEquals("scheduler_wait", (policy.decide(input) as BackgroundSyncPolicy.Verdict.Skip).reason)
    }

    @Test
    fun pauseRemainingComputes() {
        val policy = BackgroundSyncPolicy()
        // 20 دقيقة منذ آخر فشل من 30: يتبقى 10 دقائق.
        assertEquals(10 * 60_000L, policy.pauseRemainingMs(nowMs = 40 * 60_000L, lastFailureAtMs = 20 * 60_000L))
        // ما مضى فوق مدة التوقف: صفر.
        assertEquals(0L, policy.pauseRemainingMs(nowMs = 100 * 60_000L, lastFailureAtMs = 20 * 60_000L))
        // بلا فشل سابق: صفر.
        assertEquals(0L, policy.pauseRemainingMs(nowMs = 10 * 60_000L, lastFailureAtMs = 0L))
    }

    @Test
    fun backgroundEnabledRequiresSomeOptIn() {
        val policy = BackgroundSyncPolicy()
        assertTrue(policy.isBackgroundEnabled(enabledSettings()))
        assertTrue(policy.isBackgroundEnabled(CompanionSettingsModel.defaults().withVoiceAutoSend(true)))
        assertTrue(policy.isBackgroundEnabled(CompanionSettingsModel.defaults().withAutoUploadAttachments(true)))
        assertTrue(!policy.isBackgroundEnabled(CompanionSettingsModel.defaults()))
    }

    @Test
    fun configRejectsNonsense() {
        var threw = false
        try { BackgroundSyncPolicy.Config(batteryFloorPercent = 150) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    // ---------- PushNotificationGate ----------

    private fun gate(): PushNotificationGate = PushNotificationGate()

    @Test
    fun disabledByDefault() {
        val d = gate().evaluate(CompanionSettingsModel.defaults(), "عنوان", "متن", 14)
        assertEquals("disabled", (d as PushNotificationGate.Decision.Suppress).reason)
    }

    @Test
    fun showsWhenEnabledAndOutsideQuiet() {
        val g = gate()
        val d = g.evaluate(enabledSettings(), "موعد", "مراجعة الآن", 14)
        assertTrue(d is PushNotificationGate.Decision.Show)
        assertEquals("موعد", (d as PushNotificationGate.Decision.Show).title)
    }

    @Test
    fun quietHoursSuppress() {
        val g = gate()
        val settings = enabledSettings().withQuietHours(true, 23, 7)
        val d = g.evaluate(settings, "موعد", "مراجعة", 2)
        assertEquals("quiet_hours", (d as PushNotificationGate.Decision.Suppress).reason)
    }

    @Test
    fun duplicatesSuppress() {
        val g = gate()
        g.evaluate(enabledSettings(), "موعد", "مراجعة", 14)
        val d = g.evaluate(enabledSettings(), "موعد", "مراجعة", 14)
        assertEquals("duplicate", (d as PushNotificationGate.Decision.Suppress).reason)
    }

    @Test
    fun differentContentShows() {
        val g = gate()
        g.evaluate(enabledSettings(), "موعد", "مراجعة", 14)
        val d = g.evaluate(enabledSettings(), "موعد", "مراجعة رياضيات", 14)
        assertTrue(d is PushNotificationGate.Decision.Show)
    }

    @Test
    fun longTextIsTrimmed() {
        val g = gate()
        val d = g.evaluate(enabledSettings(), "ط".repeat(200), "ب".repeat(400), 14) as PushNotificationGate.Decision.Show
        assertEquals(60, d.title.length)
        assertEquals(140, d.body.length)
    }

    @Test
    fun pendingCapAndClear() {
        val g = gate()
        repeat(15) { idx -> g.evaluate(enabledSettings(), "إشعار " + idx, "", 14) }
        assertEquals(10, g.pendingCount())
        assertEquals(10, g.clearPending())
        assertEquals(0, g.pendingCount())
    }

    @Test
    fun resetDedupAllowsRepeat() {
        val g = gate()
        g.evaluate(enabledSettings(), "موعد", "مراجعة", 14)
        g.resetDedup()
        assertTrue(g.evaluate(enabledSettings(), "موعد", "مراجعة", 14) is PushNotificationGate.Decision.Show)
    }

    @Test
    fun pushNotificationConfigRejectsNonsense() {
        var threw = false
        try { PushNotificationGate.Config(maxPending = 0) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    // ---------- BatteryAwareThrottle ----------

    @Test
    fun normalConditionsGiveNormalChunk() {
        val t = BatteryAwareThrottle()
        val chunk = t.allowedChunkBytes(SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults())
        assertEquals(512L * 1024, chunk)
    }

    @Test
    fun lowDataModeShrinksChunk() {
        val t = BatteryAwareThrottle()
        val settings = CompanionSettingsModel.defaults().withLowDataMode(true)
        val chunk = t.allowedChunkBytes(SyncScheduler.BatteryState.HEALTHY, settings)
        assertEquals(128L * 1024, chunk)
    }

    @Test
    fun lowBatteryShrinksChunk() {
        val t = BatteryAwareThrottle()
        val chunk = t.allowedChunkBytes(SyncScheduler.BatteryState.LOW, CompanionSettingsModel.defaults())
        assertEquals(64L * 1024, chunk)
    }

    @Test
    fun worstCaseTakesMinimum() {
        val t = BatteryAwareThrottle()
        val settings = CompanionSettingsModel.defaults().withLowDataMode(true)
        val chunk = t.allowedChunkBytes(SyncScheduler.BatteryState.LOW, settings)
        assertEquals(64L * 1024, chunk)
    }

    @Test
    fun dataLimitCapsChunk() {
        val t = BatteryAwareThrottle()
        val settings = CompanionSettingsModel.defaults().withDataLimit(20) // الحد الأدنى
        val chunk = t.allowedChunkBytes(SyncScheduler.BatteryState.HEALTHY, settings)
        // cap = 20MB / 10 = 2MB — لا يخفض الافتراضي 512KB.
        assertEquals(512L * 1024, chunk)
    }

    @Test
    fun partsForSplitsOverChunk() {
        val t = BatteryAwareThrottle()
        assertEquals(3, t.partsFor(1_500_000, SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults()))
        assertEquals(1, t.partsFor(100_000, SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults()))
    }

    @Test
    fun partsForRejectsNonPositive() {
        var threw = false
        try { BatteryAwareThrottle().partsFor(0, SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults()) }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun activeConstraintNamesTheCause() {
        val t = BatteryAwareThrottle()
        assertNull(t.activeConstraint(SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults()))
        assertEquals("وضع البيانات المنخفضة", t.activeConstraint(SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults().withLowDataMode(true)))
        assertEquals("بطارية منخفضة", t.activeConstraint(SyncScheduler.BatteryState.LOW, CompanionSettingsModel.defaults()))
    }
}
