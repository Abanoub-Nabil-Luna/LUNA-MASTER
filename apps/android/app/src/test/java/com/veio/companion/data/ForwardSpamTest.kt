package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ForwardRuleModelTest {

    @Test
    fun sourceEqualsTargetBlocked() {
        val f = ForwardRuleModel()
        assertFalse(f.canForward("a", "a", 0))
        assertFalse(f.canForward("", "b", 0))
        assertFalse(f.canForward("a", "", 0))
        assertTrue(f.canForward("a", "b", 0))
    }

    @Test
    fun dailyLimitAndWindow() {
        val f = ForwardRuleModel(dailyLimitPerContact = 3)
        val day = 0L
        repeat(3) { assertTrue(f.canForward("src", "tgt", day)); f.recordForward("tgt", day) }
        assertFalse(f.canForward("src", "tgt", day)) // بلغ حد اليوم
        assertEquals(3, f.usedToday("tgt", day))
        // يوم جديد: تصفير
        val nextDay = 86_400_000L
        assertTrue(f.canForward("src", "tgt", nextDay))
        assertEquals(0, f.usedToday("tgt", nextDay))
    }

    @Test
    fun perContactIsolation() {
        val f = ForwardRuleModel(dailyLimitPerContact = 1)
        assertTrue(f.canForward("s", "x", 0))
        f.recordForward("x", 0)
        assertFalse(f.canForward("s", "x", 0))
        assertTrue(f.canForward("s", "y", 0)) // جهة مستقلة
        assertEquals(1, f.limit())
    }
}

class SpamHintModelTest {

    private val s = SpamHintModel()

    @Test
    fun cleanMessage() {
        assertEquals(0, s.riskScore("مرحبًا كيف حالك اليوم؟"))
        assertEquals(0, s.riskScore(""))
        assertEquals("يبدو رسالة عادية", s.advice(0))
        assertFalse(s.shouldAutoBlock(0))
    }

    @Test
    fun linksAndShouting() {
        assertTrue(s.riskScore("اضغط http://x.xyz الآن") >= 2)
        assertTrue(s.riskScore("جائزة كبيرة!! " + "مجاني ".repeat(4)) >= 1)
        val shouting = "THIS IS A VERY URGENT MESSAGE FOR YOU"
        assertTrue(s.riskScore(shouting) >= 1)
        assertTrue(s.advice(3).contains("خطر عالٍ"))
        assertTrue(s.shouldAutoBlock(3))
        assertFalse(s.shouldAutoBlock(2))
    }
}
