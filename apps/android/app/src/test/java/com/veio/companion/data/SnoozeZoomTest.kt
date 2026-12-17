package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لواجهة التأجيل وتكبير الوسائط. */
class SnoozeZoomTest {

    private val DAY = 24L * 60 * 60_000L

    // ——— MessageSnoozeUiModel ———

    @Test
    fun soonAndHourPresets() {
        val m = MessageSnoozeUiModel()
        assertEquals(15 * 60_000L, m.dueAtMillis(MessageSnoozeUiModel.Preset.SOON_15, 0) - 0)
        assertEquals(60 * 60_000L, m.dueAtMillis(MessageSnoozeUiModel.Preset.ONE_HOUR, 0) - 0)
    }

    @Test
    fun tomorrowPresetLandsAt9() {
        val m = MessageSnoozeUiModel()
        val now = DAY + 20 * 60 * 60_000L // اليوم 1، الساعة 20:00
        val due = m.dueAtMillis(MessageSnoozeUiModel.Preset.TOMORROW_9, now)
        assertEquals(DAY * 2 + 9 * 60 * 60_000L, due)
    }

    @Test
    fun tomorrowShownOnlyEvening() {
        val m = MessageSnoozeUiModel()
        assertFalse(m.showTomorrowOption(DAY + 10 * 60 * 60_000L))
        assertTrue(m.showTomorrowOption(DAY + 20 * 60 * 60_000L))
    }

    @Test
    fun labelsAndConfirmation() {
        val m = MessageSnoozeUiModel()
        assertEquals(3, m.labels().size)
        assertTrue(m.confirmation("ساعة").contains("أُجّلت"))
    }

    // ——— MediaZoomModel ———

    @Test
    fun doubleTapToggles() {
        val z = MediaZoomModel()
        assertEquals(2.5, z.doubleTap(), 0.0001)
        assertEquals(1.0, z.doubleTap(), 0.0001)
    }

    @Test
    fun pinchClampedToMax() {
        val z = MediaZoomModel(maxZoom = 4.0)
        assertEquals(3.0, z.pinch(3.0), 0.0001)
        assertEquals(4.0, z.pinch(10.0), 0.0001)
        assertEquals(1.0, z.pinch(0.0001), 0.0001)
    }

    @Test
    fun panBoundsScaleWithZoom() {
        val z = MediaZoomModel()
        assertEquals(Pair(0.0, 0.0), z.panBounds(1000, 500))
        z.doubleTap() // 2.5
        val b = z.panBounds(1000, 500)
        assertEquals(750.0, b.first, 0.0001)
        assertEquals(375.0, b.second, 0.0001)
    }

    @Test
    fun clampPanStaysInside() {
        val z = MediaZoomModel()
        z.doubleTap()
        val p = z.clampPan(9999.0, -9999.0, 1000, 500)
        assertEquals(750.0, p.first, 0.0001)
        assertEquals(-375.0, p.second, 0.0001)
    }

    @Test
    fun resetReturnsToOne() {
        val z = MediaZoomModel()
        z.pinch(2.0)
        assertEquals(1.0, z.reset(), 0.0001)
    }
}
