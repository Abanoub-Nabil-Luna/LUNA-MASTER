package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionAppLockPolicyTest {

    @Test
    fun openAppStaysUnlocked() {
        val p = CompanionAppLockPolicy()
        assertEquals(CompanionAppLockPolicy.State.UNLOCKED, p.current())
        assertTrue(p.onResume(1000))
    }

    @Test
    fun quickReturnWithinGrace() {
        val p = CompanionAppLockPolicy(graceMs = 60_000)
        p.onExit(1000)
        assertEquals(CompanionAppLockPolicy.State.GRACE, p.current())
        assertTrue(p.onResume(30_000))
        assertEquals(CompanionAppLockPolicy.State.UNLOCKED, p.current())
    }

    @Test
    fun returnAfterGraceLocks() {
        val p = CompanionAppLockPolicy(graceMs = 60_000)
        p.onExit(1000)
        assertFalse(p.onResume(120_000))
        assertEquals(CompanionAppLockPolicy.State.LOCKED, p.current())
        assertFalse(p.onResume(130_000))
    }

    @Test
    fun idleLockAfterFiveMinutes() {
        val p = CompanionAppLockPolicy()
        p.unlock(0)
        p.onInteraction(1000)
        assertFalse(p.checkIdle(1000 + 4 * 60_000))
        assertTrue(p.checkIdle(1000 + 6 * 60_000))
        assertEquals(CompanionAppLockPolicy.State.LOCKED, p.current())
    }

    @Test
    fun noInteractionNoIdleLock() {
        val p = CompanionAppLockPolicy()
        assertFalse(p.checkIdle(10L * 60 * 60 * 1000))
    }

    @Test
    fun unlockResetsEverything() {
        val p = CompanionAppLockPolicy()
        p.lockNow()
        assertFalse(p.onResume(1))
        p.unlock(2)
        assertEquals(CompanionAppLockPolicy.State.UNLOCKED, p.current())
        assertTrue(p.onResume(3))
    }
}

class ScreenshotGuardPolicyTest {

    private val g = ScreenshotGuardPolicy()

    @Test
    fun pairingAlwaysSecure() {
        assertTrue(g.decide(ScreenGuard_Screen.PAIRING, false).secure)
        assertTrue(g.decide(ScreenGuard_Screen.PAIRING, true).secure)
    }

    @Test
    fun chatDependsOnContent() {
        assertFalse(g.decide(ScreenGuard_Screen.CHAT, false).secure)
        assertTrue(g.decide(ScreenGuard_Screen.CHAT, true).secure)
    }

    @Test
    fun gallerySecureByDefault() {
        assertTrue(g.decide(ScreenGuard_Screen.GALLERY, false).secure)
    }

    @Test
    fun diagnosticsAndSettingsOpen() {
        assertFalse(g.decide(ScreenGuard_Screen.DIAGNOSTICS, true).secure)
        assertFalse(g.decide(ScreenGuard_Screen.SETTINGS, true).secure)
    }

    @Test
    fun alwaysSecureList() {
        assertEquals(listOf(ScreenGuard_Screen.PAIRING, ScreenGuard_Screen.GALLERY), g.alwaysSecure())
    }

    @Test
    fun noticeOnlyForSecure() {
        assertNull(g.notice(ScreenGuard_Screen.SETTINGS))
        assertTrue(g.notice(ScreenGuard_Screen.PAIRING)!!.contains("محمية"))
    }
}

// اسم مستعار لتفادي تعارض import مع ChatScreen في المستقبل
typealias ScreenGuard_Screen = ScreenshotGuardPolicy.Screen

class StartupHealthCheckTest {

    private val h = StartupHealthCheck()

    private fun perfect() = StartupHealthCheck.Inputs(
        queueLoaded = true, corruptQueueEntries = 0, settingsParsed = true,
        journalReadable = true, lastSyncAgeMs = 1000
    )

    @Test
    fun allGoodReady() {
        val v = h.evaluate(perfect())
        assertEquals(StartupHealthCheck.Level.READY, v.level)
        assertEquals(listOf("كل شيء جاهز"), v.notes)
        assertFalse(h.showRepairScreen(v))
    }

    @Test
    fun corruptSettingsDegrade() {
        val v = h.evaluate(perfect().copy(settingsParsed = false))
        assertEquals(StartupHealthCheck.Level.DEGRADED, v.level)
        assertTrue(v.notes[0].contains("الإعدادات تالفة"))
    }

    @Test
    fun brokenQueueNeedsRepair() {
        val v = h.evaluate(perfect().copy(queueLoaded = false))
        assertEquals(StartupHealthCheck.Level.NEEDS_REPAIR, v.level)
        assertTrue(h.showRepairScreen(v))
    }

    @Test
    fun corruptEntriesDegradedWithCount() {
        val v = h.evaluate(perfect().copy(corruptQueueEntries = 3))
        assertTrue(v.notes[0].contains("3"))
        assertEquals(StartupHealthCheck.Level.DEGRADED, v.level)
    }

    @Test
    fun staleSyncDegrades() {
        val v = h.evaluate(perfect().copy(lastSyncAgeMs = 25L * 60 * 60 * 1000))
        assertTrue(v.notes.any { it.contains("أكثر من يوم") })
        assertEquals(StartupHealthCheck.Level.DEGRADED, v.level)
    }

    @Test
    fun unreadableJournalNoted() {
        val v = h.evaluate(perfect().copy(journalReadable = false))
        assertTrue(v.notes.any { it.contains("سجل الأحداث") })
    }

    @Test
    fun multipleIssuesListed() {
        val v = h.evaluate(perfect().copy(settingsParsed = false, journalReadable = false))
        assertTrue(v.notes.size >= 2)
    }
}
