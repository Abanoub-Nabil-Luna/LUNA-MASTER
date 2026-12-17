package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionStatsDashboardTest {

    @Test
    fun recordsAccumulate() {
        val s = CompanionStatsDashboard()
        s.recordMessage("2026-02-10", 5)
        s.recordMessage("2026-02-10", 3)
        s.recordAttachment("2026-02-10", 2)
        s.recordError("2026-02-10", 1)
        val d = s.day("2026-02-10")!!
        assertEquals(8, d.messages)
        assertEquals(2, d.attachments)
        assertEquals(1, d.errors)
    }

    @Test
    fun totalsTriple() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 2); s.recordMessage("b", 1)
        s.recordAttachment("a", 4)
        s.recordError("b", 1)
        val (m, a, e) = s.totals()
        assertEquals(3, m); assertEquals(4, a); assertEquals(1, e)
    }

    @Test
    fun bestDay() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 2); s.recordMessage("b", 9)
        assertEquals("b", s.bestDay()!!.date)
    }

    @Test
    fun emptyErrorRate() {
        assertEquals(0, CompanionStatsDashboard().errorRatePercent())
    }

    @Test
    fun errorRateComputed() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 8); s.recordError("a", 2)
        assertEquals(20, s.errorRatePercent())
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeRejected() {
        s0().recordMessage("a", -1)
    }
    private fun s0() = CompanionStatsDashboard()

    @Test
    fun lastDaysWindow() {
        val s = CompanionStatsDashboard()
        for (i in 1..10) s.recordMessage("d" + i, 1)
        assertEquals(listOf("d8", "d9", "d10"), s.lastDays(3).map { it.date })
    }
}

class WeeklyReportBuilderTest {

    @Test
    fun emptyReport() {
        val r = WeeklyReportBuilder(CompanionStatsDashboard()).build(emptyList())
        assertEquals(0, r.totalMessages)
        assertEquals("لا بيانات بعد", r.lines[0])
    }

    @Test
    fun trendUp() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 1); s.recordMessage("b", 1); s.recordMessage("c", 1)
        s.recordMessage("d", 5); s.recordMessage("e", 6); s.recordMessage("f", 7)
        val r = WeeklyReportBuilder(s).buildFromDashboard(6)
        assertEquals("↑ تصاعد", r.trend)
        assertEquals(21, r.totalMessages)
    }

    @Test
    fun trendDownAndStable() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 5); s.recordMessage("b", 5); s.recordMessage("c", 1); s.recordMessage("d", 1)
        assertEquals("↓ تراجع", WeeklyReportBuilder(s).buildFromDashboard(4).trend)
        val s2 = CompanionStatsDashboard()
        s2.recordMessage("a", 2); s2.recordMessage("b", 2)
        assertEquals("→ مستقر", WeeklyReportBuilder(s2).buildFromDashboard(2).trend)
    }

    @Test
    fun linesContainDays() {
        val s = CompanionStatsDashboard()
        s.recordMessage("2026-02-10", 3)
        val r = WeeklyReportBuilder(s).buildFromDashboard(1)
        assertTrue(r.lines.any { it.startsWith("2026-02-10") })
        assertTrue(r.lines.any { it.contains("نسبة الأخطاء") })
    }

    @Test
    fun errorRateLine() {
        val s = CompanionStatsDashboard()
        s.recordMessage("a", 9); s.recordError("a", 1)
        val r = WeeklyReportBuilder(s).buildFromDashboard(1)
        assertTrue(r.lines.any { it.contains("10%") })
    }
}
