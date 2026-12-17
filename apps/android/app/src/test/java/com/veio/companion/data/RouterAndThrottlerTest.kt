package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionNotificationRouterTest {

    private val r = CompanionNotificationRouter()

    private fun ctx(vararg mods: Pair<String, Any>) : CompanionNotificationRouter.Context {
        var c = CompanionNotificationRouter.Context(
            gateDecision = "Show", gateReason = "", priority = 1,
            screenLocked = false, quietHours = false,
            digestEnabled = true, sourceMuted = false
        )
        for ((k, v) in mods) {
            c = when (k) {
                "gate" -> c.copy(gateDecision = v as String)
                "gateReason" -> c.copy(gateReason = v as String)
                "prio" -> c.copy(priority = v as Int)
                "locked" -> c.copy(screenLocked = v as Boolean)
                "quiet" -> c.copy(quietHours = v as Boolean)
                "digest" -> c.copy(digestEnabled = v as Boolean)
                "muted" -> c.copy(sourceMuted = v as Boolean)
                else -> c
            }
        }
        return c
    }

    @Test
    fun normalPriorityToTray() {
        val route = r.route(ctx())
        assertEquals(CompanionNotificationRouter.Channel.TRAY_SILENT, route.channel)
        assertTrue(route.reason.contains("عادية"))
    }

    @Test
    fun highPriorityHeadsUp() {
        val route = r.route(ctx("prio" to 2))
        assertEquals(CompanionNotificationRouter.Channel.HEADS_UP, route.channel)
        assertTrue(r.needsAlert(route.channel))
    }

    @Test
    fun lockedScreenSilentTray() {
        val route = r.route(ctx("prio" to 2, "locked" to true))
        assertEquals(CompanionNotificationRouter.Channel.TRAY_SILENT, route.channel)
        assertFalse(r.needsAlert(route.channel))
    }

    @Test
    fun quietHoursLowPriorityDigest() {
        val route = r.route(ctx("quiet" to true))
        assertEquals(CompanionNotificationRouter.Channel.DIGEST, route.channel)
    }

    @Test
    fun quietHoursLowPriorityNoDigestDrops() {
        val route = r.route(ctx("quiet" to true, "digest" to false))
        assertEquals(CompanionNotificationRouter.Channel.DROP, route.channel)
    }

    @Test
    fun quietHoursHighPrioritySilent() {
        val route = r.route(ctx("quiet" to true, "prio" to 2))
        assertEquals(CompanionNotificationRouter.Channel.TRAY_SILENT, route.channel)
        assertTrue(route.reason.contains("هدوء"))
    }

    @Test
    fun gateSuppressionDrops() {
        val route = r.route(ctx("gate" to "Suppress", "gateReason" to "مكرر"))
        assertEquals(CompanionNotificationRouter.Channel.DROP, route.channel)
        assertTrue(route.reason.contains("مكرر"))
    }

    @Test
    fun mutedWithDigest() {
        val route = r.route(ctx("muted" to true))
        assertEquals(CompanionNotificationRouter.Channel.DIGEST, route.channel)
    }

    @Test
    fun mutedWithoutDigest() {
        val route = r.route(ctx("muted" to true, "digest" to false))
        assertEquals(CompanionNotificationRouter.Channel.DROP, route.channel)
    }

    @Test
    fun describeArabic() {
        assertTrue(r.describe(CompanionNotificationRouter.Channel.HEADS_UP).contains("فورية"))
        assertTrue(r.describe(CompanionNotificationRouter.Channel.DIGEST).contains("ملخص"))
        assertTrue(r.describe(CompanionNotificationRouter.Channel.DROP).contains("تجاهل"))
    }
}

class UploadThrottlerTest {

    @Test
    fun firstSlotGranted() {
        val t = UploadThrottler()
        val s = t.requestSlot(1000)
        assertTrue(s.granted)
        assertEquals(1, t.currentInFlight())
    }

    @Test
    fun secondWithinGapWaits() {
        val t = UploadThrottler(minGapMs = 2000)
        t.requestSlot(1000)
        val s = t.requestSlot(1500)
        assertFalse(s.granted)
        assertEquals(1500L, s.waitMs)
        assertTrue(s.reason.contains("تهدئة"))
    }

    @Test
    fun afterGapGranted() {
        val t = UploadThrottler(minGapMs = 2000)
        t.requestSlot(1000)
        t.releaseSlot()
        assertTrue(t.requestSlot(3001).granted)
    }

    @Test
    fun inFlightCapBlocks() {
        val t = UploadThrottler(minGapMs = 0, maxInFlight = 2)
        assertTrue(t.requestSlot(0).granted)
        assertTrue(t.requestSlot(0).granted)
        val s = t.requestSlot(0)
        assertFalse(s.granted)
        assertTrue(s.reason.contains("متزامن"))
    }

    @Test
    fun releaseFreesSlot() {
        val t = UploadThrottler(minGapMs = 0, maxInFlight = 1)
        t.requestSlot(0)
        assertFalse(t.requestSlot(0).granted)
        t.releaseSlot()
        assertTrue(t.requestSlot(0).granted)
    }

    @Test
    fun releaseOverReleaseSafe() {
        val t = UploadThrottler()
        t.releaseSlot() // لا شيء مفتوح — آمن
        assertEquals(0, t.currentInFlight())
    }

    @Test
    fun resetClearsAll() {
        val t = UploadThrottler(minGapMs = 0, maxInFlight = 2)
        t.requestSlot(0); t.requestSlot(0)
        t.reset()
        assertEquals(0, t.currentInFlight())
        assertTrue(t.requestSlot(0).granted)
    }

    @Test
    fun zeroGapAlwaysOk() {
        val t = UploadThrottler(minGapMs = 0, maxInFlight = 8)
        assertTrue(t.requestSlot(5).granted)
        t.releaseSlot()
        assertTrue(t.requestSlot(6).granted)
    }

    @Test(expected = IllegalArgumentException::class)
    fun badInFlightRejected() {
        UploadThrottler(maxInFlight = 0)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeGapRejected() {
        UploadThrottler(minGapMs = -1)
    }
}
