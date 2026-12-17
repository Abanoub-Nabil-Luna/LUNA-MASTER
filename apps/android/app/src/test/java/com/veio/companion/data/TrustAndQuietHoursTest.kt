package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DeviceTrustEvaluationTest {

    private val t = DeviceTrustModel()

    private fun clean() = DeviceTrustModel.Inputs(
        pairedAtMs = 0L,
        consecutiveSignatureFailures = 0,
        serverAddressChanged = false,
        nowMs = 10L * 24 * 60 * 60 * 1000 // 10 أيام
    )

    @Test
    fun freshPairingTrusted() {
        val v = t.evaluate(clean())
        assertEquals(DeviceTrustModel.Level.TRUSTED, v.level)
        assertTrue(v.reasons.isEmpty())
        assertEquals("الثقة سليمة", t.line(v))
    }

    @Test
    fun stalePairingNotices() {
        val old = clean().copy(nowMs = 100L * 24 * 60 * 60 * 1000)
        val v = t.evaluate(old)
        assertEquals(DeviceTrustModel.Level.NOTICE, v.level)
        assertTrue(v.reasons[0].contains("90 يومًا"))
        assertFalse(t.needsDialog(v))
    }

    @Test
    fun signatureFailuresWarn() {
        val v = t.evaluate(clean().copy(consecutiveSignatureFailures = 3))
        assertEquals(DeviceTrustModel.Level.WARN, v.level)
        assertTrue(t.needsDialog(v))
        assertTrue(v.reasons[0].contains("3 مرات"))
    }

    @Test
    fun belowFailureThresholdNoticeFree() {
        val v = t.evaluate(clean().copy(consecutiveSignatureFailures = 2))
        assertEquals(DeviceTrustModel.Level.TRUSTED, v.level)
    }

    @Test
    fun addressChangeNotices() {
        val v = t.evaluate(clean().copy(serverAddressChanged = true))
        assertEquals(DeviceTrustModel.Level.NOTICE, v.level)
        assertTrue(v.reasons[0].contains("عنوان الخادم"))
    }

    @Test
    fun warnWinsOverNotice() {
        val v = t.evaluate(clean().copy(
            nowMs = 200L * 24 * 60 * 60 * 1000,
            consecutiveSignatureFailures = 5
        ))
        assertEquals(DeviceTrustModel.Level.WARN, v.level)
        assertEquals(2, v.reasons.size)
    }

    @Test
    fun lineFormatsNotice() {
        val v = t.evaluate(clean().copy(serverAddressChanged = true))
        assertTrue(t.line(v).startsWith("ملاحظات"))
    }
}

class QuietHoursCalculatorTest {

    @Test
    fun simpleWindow() {
        val q = QuietHoursCalculator.fromHours(13, 15)
        assertTrue(q.isQuiet(13 * 60))
        assertTrue(q.isQuiet(14 * 60))
        assertFalse(q.isQuiet(12 * 60))
        assertFalse(q.isQuiet(15 * 60))
        assertFalse(q.crossesMidnight())
    }

    @Test
    fun crossingMidnight() {
        val q = QuietHoursCalculator.fromHours(23, 7)
        assertTrue(q.crossesMidnight())
        assertTrue(q.isQuiet(23 * 60))
        assertTrue(q.isQuiet(2 * 60))
        assertTrue(q.isQuiet(6 * 60 + 59))
        assertFalse(q.isQuiet(7 * 60))
        assertFalse(q.isQuiet(12 * 60))
    }

    @Test
    fun zeroWindowMeansNoQuiet() {
        val q = QuietHoursCalculator.fromHours(9, 9)
        assertFalse(q.isQuiet(9 * 60))
        assertFalse(q.isQuiet(0))
    }

    @Test
    fun minutesUntilEndInside() {
        val q = QuietHoursCalculator.fromHours(13, 15)
        assertEquals(60, q.minutesUntilEnd(14 * 60))
        assertEquals(120, q.minutesUntilEnd(13 * 60))
    }

    @Test
    fun minutesUntilEndAcrossMidnight() {
        val q = QuietHoursCalculator.fromHours(23, 7)
        assertEquals(60, q.minutesUntilEnd(23 * 60))
        assertEquals(420, q.minutesUntilEnd(0))
        assertEquals(1, q.minutesUntilEnd(6 * 60 + 59))
    }

    @Test
    fun minutesUntilEndOutsideIsZero() {
        val q = QuietHoursCalculator.fromHours(23, 7)
        assertEquals(0, q.minutesUntilEnd(12 * 60))
    }

    @Test
    fun describeFormats() {
        val q = QuietHoursCalculator.fromHours(23, 7)
        val s = q.describe()
        assertTrue(s.contains("23:00"))
        assertTrue(s.contains("07:00"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidHourRejected() {
        QuietHoursCalculator.fromHours(24, 7)
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidMinuteRejected() {
        QuietHoursCalculator(1440, 720)
    }
}
