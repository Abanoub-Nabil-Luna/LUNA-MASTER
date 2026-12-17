package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationChannelsEditorTest {

    @Test
    fun toggleRules() {
        val e = NotificationChannelsEditor()
        assertTrue(e.setEnabled("messages", false))
        assertTrue(e.setEnabled("messages", true))
        assertFalse(e.setEnabled("system", false)) // النظام محمية
        assertFalse(e.setEnabled("ghost", true))
        assertEquals(4, e.enabledCount())
    }

    @Test
    fun importanceBounds() {
        val e = NotificationChannelsEditor()
        assertTrue(e.setImportance("sync", 0))
        assertTrue(e.setImportance("sync", 4))
        assertFalse(e.setImportance("sync", 5))
        assertFalse(e.setImportance("sync", -1))
        assertFalse(e.setImportance("ghost", 2))
        assertEquals(4, e.find("sync")?.importance)
    }

    @Test
    fun summaryStrings() {
        val e = NotificationChannelsEditor()
        e.setEnabled("attachments", false)
        val s = e.summary()
        assertEquals(4, s.size)
        assertTrue(s.any { it.startsWith("مرفقات: موقوفة") })
        assertTrue(s.any { it.startsWith("أخطاء النظام: مفعّلة") })
    }
}

class QuietHoursEditorTest {

    @Test
    fun crossingMidnight() {
        val q = QuietHoursEditor()
        assertTrue(q.configure(true, 22, 0, 7, 0))
        assertTrue(q.isQuiet(23 * 60))
        assertTrue(q.isQuiet(0))
        assertTrue(q.isQuiet(6 * 60 + 59))
        assertFalse(q.isQuiet(7 * 60))
        assertFalse(q.isQuiet(12 * 60))
    }

    @Test
    fun sameDayWindow() {
        val q = QuietHoursEditor()
        assertTrue(q.configure(true, 13, 0, 15, 0))
        assertTrue(q.isQuiet(13 * 60))
        assertTrue(q.isQuiet(14 * 60 + 59))
        assertFalse(q.isQuiet(15 * 60))
    }

    @Test
    fun disabledAndInvalid() {
        val q = QuietHoursEditor()
        assertFalse(q.isQuiet(23 * 60)) // معطلة أصلًا
        assertFalse(q.configure(true, 24, 0, 7, 0))
        assertFalse(q.configure(true, 22, 0, 24, 0))
        assertFalse(q.configure(true, 22, 60, 7, 0))
        assertFalse(q.isQuiet(23 * 60)) // ما زالت معطلة
    }

    @Test
    fun exceptionsAndDecision() {
        val q = QuietHoursEditor()
        q.configure(true, 22, 0, 7, 0)
        assertTrue(q.addException("boss"))
        assertFalse(q.addException("boss")) // مكرر
        assertFalse(q.addException(""))
        assertTrue(q.shouldNotify(23 * 60, "boss"))
        assertFalse(q.shouldNotify(23 * 60, "other"))
        assertTrue(q.shouldNotify(12 * 60, "other"))
        assertTrue(q.removeException("boss"))
        assertFalse(q.shouldNotify(23 * 60, "boss"))
    }

    @Test
    fun minutesUntilEnd() {
        val q = QuietHoursEditor()
        q.configure(true, 22, 0, 7, 0)
        assertEquals(0, q.minutesUntilEnd(12 * 60))
        assertEquals(420, q.minutesUntilEnd(0))
        assertEquals(60, q.minutesUntilEnd(6 * 60))
        assertEquals(540, q.minutesUntilEnd(22 * 60 + 30))
    }
}
