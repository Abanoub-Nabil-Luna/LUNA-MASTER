package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class QuickReplyModelTest {

    @Test
    fun emptyStart() {
        val q = QuickReplyModel()
        assertTrue(q.suggestions().isEmpty())
    }

    @Test
    fun addAndList() {
        val q = QuickReplyModel()
        assertTrue(q.addSuggestion("شكرًا لك"))
        assertEquals(listOf("شكرًا لك"), q.suggestions())
    }

    @Test
    fun usageReorders() {
        val q = QuickReplyModel()
        q.addSuggestion("أول"); q.addSuggestion("ثانٍ")
        q.recordUse("أول", 100)
        assertEquals(listOf("أول", "ثانٍ"), q.suggestions())
        q.recordUse("ثانٍ", 200)
        assertEquals(listOf("ثانٍ", "أول"), q.suggestions())
    }

    @Test
    fun duplicateAddIgnored() {
        val q = QuickReplyModel()
        assertTrue(q.addSuggestion("مرحبا"))
        assertTrue(q.addSuggestion("مرحبا")) // موجود — بلا تكرار
        assertEquals(1, q.size())
    }

    @Test
    fun capEnforcedWithEviction() {
        val q = QuickReplyModel(maxReplies = 3)
        q.addSuggestion("أ"); q.addSuggestion("ب"); q.addSuggestion("ج")
        q.addSuggestion("د") // يهجر الأقل (كلها صفر → أول مدخل)
        assertEquals(3, q.size())
        assertTrue(!q.suggestions().contains("أ"))
    }

    @Test
    fun usedItemsSurviveTrim() {
        val q = QuickReplyModel(maxReplies = 2)
        q.addSuggestion("قديم")
        q.addSuggestion("مستخدم")
        q.recordUse("مستخدم", 5)
        q.addSuggestion("جديد")
        // "قديم" (صفر) يُهجر قبل "مستخدم".
        assertTrue(q.suggestions().contains("مستخدم"))
        assertTrue(!q.suggestions().contains("قديم"))
    }

    @Test
    fun blankRejected() {
        val q = QuickReplyModel()
        assertFalse(q.addSuggestion("   "))
        assertEquals(0, q.size())
    }

    @Test
    fun newlineFlattenedAndCapped() {
        val q = QuickReplyModel()
        q.addSuggestion("سطر1\nسطر2")
        val s = q.suggestions()[0]
        assertFalse(s.contains('\n'))
        assertEquals("سطر1 سطر2", s)
        q.addSuggestion("ط".repeat(100))
        assertEquals(80, q.suggestions().last().length)
    }

    @Test
    fun removeWorks() {
        val q = QuickReplyModel()
        q.addSuggestion("اذهب")
        q.remove("اذهب")
        assertEquals(0, q.size())
    }

    @Test
    fun clearAll() {
        val q = QuickReplyModel()
        q.addSuggestion("أ"); q.addSuggestion("ب")
        q.clear()
        assertEquals(0, q.size())
    }
}

class CompanionBackupPlannerTest {

    private val p = CompanionBackupPlanner()

    private fun item(name: String, size: Long, prio: Int = 5, essential: Boolean = false) =
        CompanionBackupPlanner.Item(name, size, prio, essential)

    @Test
    fun emptyPlan() {
        val plan = p.plan(emptyList())
        assertTrue(plan.included.isEmpty())
        assertEquals(0, plan.totalBytes)
    }

    @Test
    fun essentialsFirst() {
        val plan = p.plan(listOf(
            item("optional_big", 8L * 1024 * 1024, prio = 9),
            item("settings", 100_000, prio = 1, essential = true)
        ))
        assertEquals(listOf("settings"), plan.included.map { it.name })
        assertEquals(listOf("optional_big"), plan.excluded.map { it.name })
    }

    @Test
    fun capNeverExceeded() {
        val plan = p.plan(listOf(
            item("a", 6L * 1024 * 1024, prio = 1, essential = true),
            item("b", 6L * 1024 * 1024, prio = 2)
        ))
        assertTrue(plan.totalBytes <= 10L * 1024 * 1024)
        assertEquals(1, plan.included.size)
    }

    @Test
    fun priorityOrderWithinEssential() {
        val plan = p.plan(listOf(
            item("second", 1_000, prio = 2, essential = true),
            item("first", 1_000, prio = 1, essential = true)
        ))
        assertEquals(listOf("first", "second"), plan.included.map { it.name })
    }

    @Test
    fun feasibleFalseWhenEssentialExcluded() {
        val tooBig = listOf(item("huge_essential", 20L * 1024 * 1024, essential = true))
        assertFalse(p.feasible(tooBig))
        assertTrue(p.feasible(listOf(item("ok", 1_000, essential = true))))
    }

    @Test
    fun negativeSizeAndBlankNameFiltered() {
        val plan = p.plan(listOf(
            item("bad", -5, essential = true),
            item("", 100, essential = true)
        ))
        assertTrue(plan.included.isEmpty())
    }

    @Test
    fun describeArabic() {
        val plan = p.plan(listOf(item("settings", 2L * 1024 * 1024, essential = true)))
        val s = p.describe(plan)
        assertTrue(s.contains("نسخة محلية"))
        assertTrue(s.contains("2 ميجابايت"))
    }

    @Test
    fun describeMentionsExcluded() {
        val plan = p.plan(listOf(
            item("s", 1_000, essential = true),
            item("big", 20L * 1024 * 1024)
        ))
        assertTrue(p.describe(plan).contains("استُبعد 1"))
    }

    @Test
    fun zeroSizeItemIncluded() {
        val plan = p.plan(listOf(item("empty", 0, essential = true)))
        assertEquals(1, plan.included.size)
        assertEquals(0, plan.totalBytes)
    }
}
