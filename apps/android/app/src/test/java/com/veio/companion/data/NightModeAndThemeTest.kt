package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NightModeSchedulerTest {

    private val s = NightModeScheduler(startMinuteOfDay = 21 * 60, endMinuteOfDay = 7 * 60)

    @Test
    fun crossMidnightWindow() {
        assertTrue(s.isActiveAt(22 * 60))
        assertTrue(s.isActiveAt(3 * 60))
        assertTrue(s.isActiveAt(7 * 60))
        assertFalse(s.isActiveAt(12 * 60))
    }

    @Test
    fun sameDayWindow() {
        val day = NightModeScheduler(startMinuteOfDay = 600, endMinuteOfDay = 700)
        assertTrue(day.isActiveAt(650))
        assertFalse(day.isActiveAt(599))
        assertFalse(day.isActiveAt(701))
    }

    @Test
    fun minutesUntilStart() {
        assertEquals(0, s.minutesUntilStart(22 * 60))
        assertEquals(60, s.minutesUntilStart(20 * 60))
        assertEquals(120, s.minutesUntilStart(23 * 60 + 59))
    }

    @Test
    fun windowDuration() {
        // 21:00 → 07:00 عبر منتصف الليل = 601 دقيقة
        assertEquals(601, s.windowDurationMinutes())
    }

    @Test
    fun followSystemFlag() {
        assertTrue(s.shouldFollowSystem(true))
        assertFalse(s.shouldFollowSystem(false))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidMinuteThrows() {
        s.isActiveAt(1500)
    }
}

class ThemePreferenceModelTest {

    private val t = ThemePreferenceModel()

    @Test
    fun explicitModesWin() {
        t.setMode(ThemePreferenceModel.Mode.DARK)
        assertTrue(t.resolveDark(1200, systemDark = false))
        t.setMode(ThemePreferenceModel.Mode.LIGHT)
        assertFalse(t.resolveDark(1200, systemDark = true))
    }

    @Test
    fun systemFollowsDarkOrWindow() {
        t.setMode(ThemePreferenceModel.Mode.SYSTEM)
        assertTrue(t.resolveDark(1200, systemDark = true))
        assertTrue(t.resolveDark(3 * 60, systemDark = false))
        assertFalse(t.resolveDark(1200, systemDark = false))
    }

    @Test
    fun highContrastFactor() {
        assertEquals(1.0, t.contrastFactor(), 0.001)
        t.setHighContrast(true)
        assertEquals(1.5, t.contrastFactor(), 0.001)
    }

    @Test
    fun describeChanges() {
        t.setMode(ThemePreferenceModel.Mode.LIGHT)
        assertEquals("فاتح دائم", t.describe())
        t.setMode(ThemePreferenceModel.Mode.SYSTEM)
        assertEquals("حسب النظام والمجدول", t.describe())
    }
}
