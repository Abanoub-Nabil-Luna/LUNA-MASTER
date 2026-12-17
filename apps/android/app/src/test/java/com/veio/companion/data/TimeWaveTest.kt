package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لفواصل الوقت وأعمدة الموجة. */
class TimeWaveTest {

    private val DAY = 24L * 60 * 60_000L
    private val MIN = 60_000L

    // ——— TimeDividerModel ———

    @Test
    fun sameDayCloseGapNoDivider() {
        val d = TimeDividerModel(gapMinutes = 30)
        assertNull(d.dividerText(10 * MIN, 20 * MIN))
    }

    @Test
    fun gapShowsToday() {
        val d = TimeDividerModel(gapMinutes = 30)
        assertEquals("اليوم", d.dividerText(0, 45 * MIN))
    }

    @Test
    fun dayBoundariesLabels() {
        val d = TimeDividerModel(gapMinutes = 1)
        assertEquals("أمس", d.dividerText(0, DAY + 2 * MIN))
        assertEquals("منذ 3 أيام", d.dividerText(0, 3 * DAY + 2 * MIN))
        assertEquals("أقدم", d.dividerText(0, 9 * DAY))
    }

    @Test
    fun invertedOrderNull() {
        val d = TimeDividerModel()
        assertNull(d.dividerText(1000, 500))
    }

    @Test
    fun bubbleTimeFormat() {
        val d = TimeDividerModel()
        assertEquals("00:05", d.bubbleTime(5 * MIN))
        assertEquals("13:07", d.bubbleTime(13 * 60 * MIN + 7 * MIN))
    }

    @Test
    fun crossingDayDetected() {
        val d = TimeDividerModel()
        assertTrue(d.crossesDayBoundary(DAY - 1, DAY + 1))
    }

    // ——— WaveformBarsModel ———

    @Test
    fun barsDownsampledAndNormalized() {
        val m = WaveformBarsModel(barCount = 4)
        val bars = m.toBars(listOf(0.0, 0.5, 1.0, 0.5, 0.0, 0.25, 0.5, 0.75))
        assertEquals(4, bars.size)
        assertTrue(bars.all { it in 0.0..1.0 })
        assertEquals(1.0, bars.maxOrNull()!!, 0.0001)
    }

    @Test
    fun emptyAndFlatEnergy() {
        val m = WaveformBarsModel(barCount = 5)
        assertEquals(listOf(0.0, 0.0, 0.0, 0.0, 0.0), m.toBars(emptyList()))
        assertEquals(listOf(0.0, 0.0, 0.0, 0.0, 0.0), m.toBars(listOf(0.0, 0.0)))
    }

    @Test
    fun filledBarsRounds() {
        val m = WaveformBarsModel(barCount = 10)
        assertEquals(0, m.filledBars(0.0))
        assertEquals(5, m.filledBars(0.54))
        assertEquals(10, m.filledBars(1.0))
    }

    @Test
    fun durationTextFormat() {
        val m = WaveformBarsModel()
        assertEquals("0:05", m.durationText(5_000))
        assertEquals("2:09", m.durationText(129_000))
    }
}
