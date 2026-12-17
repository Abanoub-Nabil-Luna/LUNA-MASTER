package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DeviceTrustEvaluationTest {

    private val trust = DeviceTrustModel()

    private fun clean() = DeviceTrustModel.Inputs(
        pairedAtMs = 0L,
        consecutiveSignatureFailures = 0,
        serverAddressChanged = false,
        nowMs = 10L * 24 * 60 * 60 * 1000
    )

    @Test
    fun freshPairingTrusted() {
        val result = trust.evaluate(clean())
        assertEquals(DeviceTrustModel.Level.TRUSTED, result.level)
        assertTrue(result.reasons.isEmpty())
        assertEquals("الثقة سليمة", trust.line(result))
    }

    @Test
    fun stalePairingNotices() {
        val result = trust.evaluate(clean().copy(nowMs = 100L * 24 * 60 * 60 * 1000))
        assertEquals(DeviceTrustModel.Level.NOTICE, result.level)
        assertTrue(result.reasons[0].contains("90 يومًا"))
        assertFalse(trust.needsDialog(result))
    }

    @Test
    fun signatureFailuresWarn() {
        val result = trust.evaluate(clean().copy(consecutiveSignatureFailures = 3))
        assertEquals(DeviceTrustModel.Level.WARN, result.level)
        assertTrue(trust.needsDialog(result))
        assertTrue(result.reasons[0].contains("3 مرات"))
    }

    @Test
    fun belowFailureThresholdNoticeFree() {
        val result = trust.evaluate(clean().copy(consecutiveSignatureFailures = 2))
        assertEquals(DeviceTrustModel.Level.TRUSTED, result.level)
    }

    @Test
    fun addressChangeNotices() {
        val result = trust.evaluate(clean().copy(serverAddressChanged = true))
        assertEquals(DeviceTrustModel.Level.NOTICE, result.level)
        assertTrue(result.reasons[0].contains("عنوان الخادم"))
    }

    @Test
    fun warnWinsOverNotice() {
        val result = trust.evaluate(clean().copy(
            nowMs = 200L * 24 * 60 * 60 * 1000,
            consecutiveSignatureFailures = 5
        ))
        assertEquals(DeviceTrustModel.Level.WARN, result.level)
        assertEquals(2, result.reasons.size)
    }

    @Test
    fun lineFormatsNotice() {
        val result = trust.evaluate(clean().copy(serverAddressChanged = true))
        assertTrue(trust.line(result).startsWith("ملاحظات"))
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
