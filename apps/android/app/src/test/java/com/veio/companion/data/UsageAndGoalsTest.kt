package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DailyUsageStatsTest {

    @Test
    fun bumpsAccumulate() {
        val s = DailyUsageStats()
        s.bumpMessages("2026-02-10", 3)
        s.bumpMessages("2026-02-10", 2)
        s.bumpAttachments("2026-02-10")
        s.bumpVoice("2026-02-11", 2)
        val d1 = s.day("2026-02-10")!!
        assertEquals(5, d1.messages)
        assertEquals(1, d1.attachments)
        assertEquals(2, s.day("2026-02-11")!!.voiceNotes)
    }

    @Test
    fun totals() {
        val s = DailyUsageStats()
        s.bumpMessages("a", 1); s.bumpMessages("b", 2)
        s.bumpAttachments("a", 3)
        val t = s.total()
        assertEquals(3, t.messages)
        assertEquals(3, t.attachments)
    }

    @Test
    fun streakCountsConsecutive() {
        val s = DailyUsageStats()
        s.bumpMessages("2026-02-08")
        s.bumpMessages("2026-02-09")
        s.bumpMessages("2026-02-10")
        assertEquals(3, s.streak("2026-02-10"))
        assertEquals(0, s.streak("2026-02-11")) // اليوم غير موجود
    }

    @Test
    fun blankIgnored() {
        val s = DailyUsageStats()
        s.bumpMessages("")
        assertNull(s.day(""))
    }

    @Test
    fun bestDay() {
        val s = DailyUsageStats()
        s.bumpMessages("a", 1)
        s.bumpMessages("b", 7)
        assertEquals("b", s.bestDayByMessages())
    }
}

class UsageGoalsTest {

    private val g = UsageGoals(dailyMessages = 50, dailyAttachments = 10)

    @Test
    fun percentsCapped() {
        assertEquals(50, g.messagePercent(25))
        assertEquals(100, g.messagePercent(80)) // فوق الهدف يقص
        assertEquals(0, g.messagePercent(0))
        assertEquals(100, g.attachmentPercent(10))
    }

    @Test
    fun neutralTexts() {
        assertEquals("أنجزت هدف اليوم — أحسنت", g.messageText(50))
        assertEquals("لم تبدأ بعد — لا ضغط", g.messageText(0))
        assertTrue(g.messageText(25).contains("تقدم لطيف"))
    }

    @Test
    fun goalMet() {
        assertTrue(g.isGoalMet(50, 50))
        assertEquals(false, g.isGoalMet(49, 50))
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeDoneThrows() {
        g.messagePercent(-1)
    }

    @Test(expected = IllegalArgumentException::class)
    fun badGoalThrows() {
        UsageGoals(dailyMessages = 0)
    }
}
