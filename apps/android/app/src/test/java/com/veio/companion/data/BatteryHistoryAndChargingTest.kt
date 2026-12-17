package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BatteryHistoryModelTest {

    private val h = BatteryHistoryModel()

    private val hour = 3_600_000L

    @Test
    fun addValidatesPercent() {
        assertTrue(h.add(1000, 50, false))
        assertTrue(!h.add(1000, -1, false))
        assertTrue(!h.add(1000, 101, false))
        assertEquals(1, h.size())
    }

    @Test
    fun drainComputation() {
        h.add(0, 100, false)
        h.add(2 * hour, 80, false)
        val d = h.drainPerHour()!!
        assertEquals(-10.0, d, 0.01)
    }

    @Test
    fun drainIgnoresChargingSamples() {
        h.add(0, 100, false)
        h.add(hour, 95, true) // شحن بينهما — يُتجاهل
        h.add(2 * hour, 80, false)
        assertEquals(-10.0, h.drainPerHour()!!, 0.01)
    }

    @Test
    fun insufficientDataNull() {
        assertNull(h.drainPerHour())
        h.add(0, 100, false)
        assertNull(h.drainPerHour())
    }

    @Test
    fun shortWindowNull() {
        h.add(0, 100, false)
        h.add(600_000, 99, false) // 10 دقائق فقط
        assertNull(h.drainPerHour())
    }

    @Test
    fun recommendations() {
        h.add(0, 100, false); h.add(2 * hour, 60, false)
        assertTrue(h.recommendation().contains("خفف"))
        val h2 = BatteryHistoryModel()
        h2.add(0, 100, false); h2.add(2 * hour, 92, false)
        assertTrue(h2.recommendation().contains("معتاد"))
        val h3 = BatteryHistoryModel()
        h3.add(0, 50, false); h3.add(2 * hour, 50, false)
        assertTrue(h3.recommendation().contains("كامل"))
        val h4 = BatteryHistoryModel()
        assertTrue(h4.recommendation().contains("غير كافية"))
    }

    @Test
    fun capAt96() {
        repeat(120) { h.add(it * 1000L, 50, false) }
        assertEquals(96, h.size())
        assertEquals(24 * 1000L, h.all().first().atMs)
    }
}

class ChargingSessionTrackerTest {

    private val t = ChargingSessionTracker()

    @Test
    fun startOngoingEnd() {
        assertEquals("started", t.observe(0, true, 1))
        assertEquals("ongoing", t.observe(60_000, true, 1))
        assertEquals(2, t.currentSession()!!.samplesCount)
        assertEquals("ended", t.observe(120_000, false, 1))
        assertNull(t.currentSession())
        assertEquals(1, t.completedTodayCount())
    }

    @Test
    fun shortSessionMarked() {
        assertEquals("started", t.observe(0, true, 1))
        assertEquals("ended_short", t.observe(1000, false, 1))
    }

    @Test
    fun noChargeNoEvent() {
        assertEquals("none", t.observe(0, false, 1))
        assertEquals(0, t.completedTodayCount())
    }

    @Test
    fun bulkAllowedOnlyDuringSession() {
        assertTrue(!t.bulkUploadAllowed())
        t.observe(0, true, 1)
        assertTrue(t.bulkUploadAllowed())
        t.observe(60_000, false, 1)
        assertTrue(!t.bulkUploadAllowed())
    }

    @Test
    fun dayRollResetsCounter() {
        t.observe(0, true, 1)
        t.observe(1000, false, 1)
        t.observe(2000, true, 1)
        t.observe(3000, false, 1)
        assertEquals(2, t.completedTodayCount())
        t.observe(4000, false, 2) // يوم جديد
        assertEquals(0, t.completedTodayCount())
    }

    @Test
    fun durationMinutes() {
        t.observe(0, true, 1)
        assertEquals(5, t.currentDurationMinutes(5 * 60_000)!!)
        t.observe(6 * 60_000, false, 1)
        assertNull(t.currentDurationMinutes(7 * 60_000))
    }

    @Test
    fun resetDayWorks() {
        t.observe(0, true, 1)
        t.observe(1000, false, 1)
        t.resetDay()
        assertEquals(0, t.completedTodayCount())
    }
}
