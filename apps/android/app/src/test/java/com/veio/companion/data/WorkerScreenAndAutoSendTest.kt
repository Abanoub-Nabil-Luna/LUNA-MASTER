package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionSyncWorkerContractTest {

    private val c = CompanionSyncWorkerContract()

    private fun allowed() = CompanionSyncWorkerContract.RunInput(true, null, true)

    @Test
    fun allowedRunCompletesAllPhases() {
        val r = c.phases(allowed())
        assertEquals(5, r.size)
        assertEquals(CompanionSyncWorkerContract.Phase.entries, r.map { it.phase })
        assertEquals(CompanionSyncWorkerContract.Outcome.COMPLETED, c.summarize(r))
    }

    @Test
    fun policyDeniedSkipsEverythingWithReason() {
        val r = c.phases(allowed().copy(policyAllowed = false, skipReason = "ساعات هدوء"))
        assertTrue(r.all { it.outcome == CompanionSyncWorkerContract.Outcome.SKIPPED })
        assertTrue(r.all { it.detail == "ساعات هدوء" })
        assertEquals(CompanionSyncWorkerContract.Outcome.SKIPPED, c.summarize(r))
    }

    @Test
    fun noNetworkSkipsWithNetworkReason() {
        val r = c.phases(allowed().copy(networkAvailable = false))
        assertTrue(r.all { it.detail == "لا شبكة" })
    }

    @Test
    fun defaultSkipReasonWhenNull() {
        val r = c.phases(allowed().copy(policyAllowed = false, skipReason = null))
        assertTrue(r.all { it.detail.contains("سياسة") })
    }

    @Test
    fun partialWhenMixed() {
        val results = listOf(
            CompanionSyncWorkerContract.PhaseResult(
                CompanionSyncWorkerContract.Phase.CHECK_POLICY,
                CompanionSyncWorkerContract.Outcome.COMPLETED, 0, ""
            ),
            CompanionSyncWorkerContract.PhaseResult(
                CompanionSyncWorkerContract.Phase.POLL_MESSAGES,
                CompanionSyncWorkerContract.Outcome.SKIPPED, 0, "خطأ"
            )
        )
        assertEquals(CompanionSyncWorkerContract.Outcome.PARTIAL, c.summarize(results))
    }

    @Test
    fun emptyResultsAreSkipped() {
        assertEquals(CompanionSyncWorkerContract.Outcome.SKIPPED, c.summarize(emptyList()))
    }

    @Test
    fun journalLineIsSingle() {
        val r = c.phases(allowed())
        val line = c.journalLine(r, CompanionSyncWorkerContract.Outcome.COMPLETED)
        assertTrue(line.lines().size == 1)
        assertTrue(line.contains("sync=completed"))
        assertTrue(line.contains("skipped=0/5"))
    }
}

class ScreenStateGateTest {

    private val g = ScreenStateGate()

    @Test
    fun headsUpOnActiveScreen() {
        val d = g.shouldShowHeadsUp(ScreenStateGate.Screen.ON_UNLOCKED, quietHours = false)
        assertTrue(d.show)
        assertTrue(d.reason.contains("نشطة"))
    }

    @Test
    fun lockedScreenFallsBackToDrawer() {
        val d = g.shouldShowHeadsUp(ScreenStateGate.Screen.ON_LOCKED, quietHours = false)
        assertTrue(!d.show)
        assertTrue(d.reason.contains("درج الإشعارات"))
    }

    @Test
    fun quietHoursOverrideEverything() {
        val d = g.shouldShowHeadsUp(ScreenStateGate.Screen.OFF, quietHours = true)
        assertTrue(!d.show)
        assertTrue(d.reason.contains("هدوء"))
    }

    @Test
    fun offScreenMayWake() {
        assertTrue(g.shouldShowHeadsUp(ScreenStateGate.Screen.OFF, quietHours = false).show)
    }

    @Test
    fun mediaPreloadNeedsWifi() {
        assertTrue(g.shouldPreloadMedia(ScreenStateGate.Screen.ON_UNLOCKED, onWifi = true).show)
        assertTrue(!g.shouldPreloadMedia(ScreenStateGate.Screen.ON_UNLOCKED, onWifi = false).show)
        assertTrue(!g.shouldPreloadMedia(ScreenStateGate.Screen.OFF, onWifi = true).show)
    }

    @Test
    fun journalFlushEagerOnScreen() {
        assertTrue(g.shouldFlushJournal(ScreenStateGate.Screen.ON_UNLOCKED, pendingEvents = 1))
        assertTrue(g.shouldFlushJournal(ScreenStateGate.Screen.ON_LOCKED, pendingEvents = 3))
    }

    @Test
    fun journalBatchesWhenOff() {
        assertTrue(!g.shouldFlushJournal(ScreenStateGate.Screen.OFF, pendingEvents = 5))
        assertTrue(g.shouldFlushJournal(ScreenStateGate.Screen.OFF, pendingEvents = 25))
    }
}

class VoiceAutoSendPolicyTest {

    private val p = VoiceAutoSendPolicy()

    private fun ok() = VoiceAutoSendPolicy.Inputs(
        userEnabledAutoSend = true, durationMs = 30_000, screenOn = true,
        chargerPlugged = true, batteryPercent = 80, networkMetered = false
    )

    @Test
    fun disabledByUserAlwaysHolds() {
        val d = p.decide(ok().copy(userEnabledAutoSend = false))
        assertTrue(!d.autoSend)
        assertTrue(d.reason.contains("معطل"))
    }

    @Test
    fun tooShortStaysDraft() {
        val d = p.decide(ok().copy(durationMs = 200))
        assertTrue(!d.autoSend)
        assertTrue(d.reason.contains("مسودة"))
    }

    @Test
    fun tooLongStaysDraft() {
        val d = p.decide(ok().copy(durationMs = 700_000))
        assertTrue(!d.autoSend)
        assertTrue(d.reason.contains("10 دقائق"))
    }

    @Test
    fun meteredWithLowBatteryDelays() {
        val d = p.decide(ok().copy(networkMetered = true, chargerPlugged = false, batteryPercent = 20))
        assertTrue(!d.autoSend)
        assertTrue(d.reason.contains("مؤجل"))
    }

    @Test
    fun meteredWithChargerSends() {
        val d = p.decide(ok().copy(networkMetered = true, chargerPlugged = true, batteryPercent = 20))
        assertTrue(d.autoSend)
    }

    @Test
    fun goodConditionsSend() {
        assertTrue(p.decide(ok()).autoSend)
    }

    @Test
    fun transcriptionGate() {
        assertTrue(p.shouldTranscribe(10_000, transcriptionEnabled = true).autoSend)
        assertTrue(!p.shouldTranscribe(10_000, transcriptionEnabled = false).autoSend)
        assertTrue(!p.shouldTranscribe(400_000, transcriptionEnabled = true).autoSend)
    }
}
