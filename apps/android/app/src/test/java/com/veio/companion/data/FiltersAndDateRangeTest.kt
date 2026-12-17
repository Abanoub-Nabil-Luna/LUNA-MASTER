package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MessageSearchFiltersTest {

    private fun msg(id: String, text: Boolean = true, voice: Boolean = false, att: Int = 0, unread: Boolean = false, at: Long = 100) =
        MessageSearchFilters.Msg(id, text, voice, att, unread, at)

    @Test
    fun kindFilters() {
        val f = MessageSearchFilters()
        f.setKind(MessageSearchFilters.KindFilter.VOICE)
        assertTrue(f.matches(msg("v", text = false, voice = true)))
        assertFalse(f.matches(msg("t")))
    }

    @Test
    fun attachmentOnly() {
        val f = MessageSearchFilters()
        f.setAttachmentOnly(true)
        assertTrue(f.matches(msg("a", text = false, att = 1)))
        assertFalse(f.matches(msg("b", att = 0)))
    }

    @Test
    fun unreadOnly() {
        val f = MessageSearchFilters()
        f.setUnreadOnly(true)
        assertTrue(f.matches(msg("u", unread = true)))
        assertFalse(f.matches(msg("r", unread = false)))
    }

    @Test
    fun dateRange() {
        val f = MessageSearchFilters()
        assertTrue(f.setDateRange(50, 150))
        assertTrue(f.matches(msg("in", at = 100)))
        assertFalse(f.matches(msg("old", at = 10)))
        assertFalse(f.setDateRange(200, 100))
    }

    @Test
    fun combinedAndReset() {
        val f = MessageSearchFilters()
        f.setKind(MessageSearchFilters.KindFilter.ATTACHMENT)
        f.setUnreadOnly(true)
        assertEquals(2, f.activeCount())
        val list = listOf(msg("a", text = false, att = 2, unread = true), msg("b", att = 1, unread = false))
        assertEquals(listOf("a"), f.apply(list).map { it.id })
        f.reset()
        assertEquals(0, f.activeCount())
        assertEquals(2, f.apply(list).size)
    }
}

class DateRangeFilterModelTest {

    private val day = 24L * 60 * 60 * 1000

    @Test
    fun presetsResolve() {
        val m = DateRangeFilterModel()
        m.setPreset(DateRangeFilterModel.Preset.WEEK)
        val (a, b) = m.resolve(day * 100)
        assertEquals(day * 93, a)
        assertEquals(day * 100, b)
        assertEquals(7, m.spanDays())
    }

    @Test
    fun customRange() {
        val m = DateRangeFilterModel()
        assertTrue(m.setCustom(day, day * 10))
        assertEquals(DateRangeFilterModel.Preset.CUSTOM, m.preset)
        assertEquals(9, m.spanDays())
    }

    @Test
    fun customTooLongRejected() {
        val m = DateRangeFilterModel(maxSpanDays = 30)
        assertFalse(m.setCustom(0, day * 31))
        assertEquals("مخصص", m.label()) // بقي على مخصص السابق أو افتراضي
    }

    @Test
    fun customInvalidRejected() {
        val m = DateRangeFilterModel()
        assertFalse(m.setCustom(day * 10, day))
        assertFalse(m.setCustom(-1, day))
    }

    @Test
    fun alwaysValidForPresets() {
        val m = DateRangeFilterModel()
        for (p in DateRangeFilterModel.Preset.values()) {
            if (p == DateRangeFilterModel.Preset.CUSTOM) continue
            m.setPreset(p)
            assertTrue(m.isValid())
        }
    }
}
