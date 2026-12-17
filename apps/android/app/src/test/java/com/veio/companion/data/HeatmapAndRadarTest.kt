package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ActivityHeatmapTest {

    @Test
    fun recordAndRead() {
        val h = ActivityHeatmap()
        assertTrue(h.record(2, 14, 5))
        assertEquals(5, h.value(2, 14))
        assertFalse(h.record(7, 0))
        assertFalse(h.record(0, 24))
        assertFalse(h.record(0, 0, -1))
        assertEquals(0, h.value(9, 9))
    }

    @Test
    fun levelsRelative() {
        val h = ActivityHeatmap()
        h.record(0, 8, 10)
        h.record(0, 9, 5)
        h.record(1, 8, 1)
        assertEquals(4, h.level(0, 8))
        assertEquals(2, h.level(0, 9))
        assertEquals(0, h.level(6, 23)) // صفر مطلق
    }

    @Test
    fun peak() {
        val h = ActivityHeatmap()
        assertNull(h.peak())
        h.record(3, 20, 7)
        h.record(1, 9, 3)
        assertEquals(Pair(3, 20), h.peak())
    }

    @Test
    fun totalsAndReset() {
        val h = ActivityHeatmap()
        h.record(0, 0, 2); h.record(0, 1, 3); h.record(1, 0, 5)
        assertEquals(10, h.weekTotal())
        assertEquals(5, h.dayTotal(0))
        assertEquals(0, h.dayTotal(9))
        h.reset()
        assertEquals(0, h.weekTotal())
    }
}

class SafetyRadarModelTest {

    @Test
    fun setAndGet() {
        val r = SafetyRadarModel()
        assertTrue(r.set("conn", 1))
        assertEquals(1, r.scoreOf("conn"))
        assertFalse(r.set("ghost", 1))
        assertFalse(r.set("conn", 3))
        assertFalse(r.set("conn", -1))
        assertEquals(-1, r.scoreOf("ghost"))
    }

    @Test
    fun totalAndWeakest() {
        val r = SafetyRadarModel()
        assertEquals(8, r.total())
        assertEquals(8, r.maxTotal())
        r.set("quota", 0)
        assertEquals("quota", r.weakest()?.id)
    }

    @Test
    fun recommendations() {
        val r = SafetyRadarModel()
        assertEquals("كل المؤشرات في أفضل حال", r.recommendation())
        r.set("token", 1)
        assertEquals("انتبه لـ: رمز الجهاز", r.recommendation())
        r.set("token", 0)
        assertEquals("يتطلب إجراء عاجل: رمز الجهاز", r.recommendation())
    }
}
