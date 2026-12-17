package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للملصقات وتجميع التفاعلات. */
class StickerReactionTest {

    // ——— StickerPickerModel ———

    @Test
    fun recentsMoveFrontAndCap() {
        val p = StickerPickerModel(recentsCap = 3)
        p.onPicked("a")
        p.onPicked("b")
        p.onPicked("c")
        p.onPicked("a")   // a تتصدر
        assertEquals(listOf("a", "c", "b"), p.recents())
        p.onPicked("d")   // يزيل الأقدم b
        assertEquals(listOf("d", "a", "c"), p.recents())
    }

    @Test
    fun categoriesFixedAndGridStable() {
        val p = StickerPickerModel()
        assertEquals(5, p.categories().size)
        val grid = p.gridFor("عمل")
        assertEquals(12, grid.size)
        assertEquals("work_01", grid[0])
    }

    @Test
    fun unknownCategoryRejected() {
        val p = StickerPickerModel()
        var threw = false
        try { p.gridFor("غير موجودة") } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun clearRecentsEmpties() {
        val p = StickerPickerModel()
        p.onPicked("x")
        assertTrue(p.clearRecents())
        assertTrue(p.recents().isEmpty())
    }

    // ——— ReactionSummaryModel ———

    @Test
    fun countsAggregateAndRank() {
        val m = ReactionSummaryModel()
        m.onReaction("👍", false)
        m.onReaction("👍", false)
        m.onReaction("❤️", false)
        m.onReaction("❤️", false)
        m.onReaction("😂", false)
        val top = m.topThree()
        assertEquals("👍", top[0].first)
        assertEquals(2, top[0].second)
        assertEquals(5, m.total())
        assertTrue(m.badgeText().contains("👍 2"))
    }

    @Test
    fun unknownEmojiRejected() {
        val m = ReactionSummaryModel()
        assertFalse(m.onReaction("🦄", false))
        assertEquals(0, m.total())
    }

    @Test
    fun unreactRemovesMine() {
        val m = ReactionSummaryModel()
        m.onReaction("❤️", true)
        assertEquals("❤️", m.myReaction())
        m.onUnreact()
        assertNull(m.myReaction())
        assertEquals(0, m.total())
    }

    @Test
    fun unreactWithoutMineIsFalse() {
        val m = ReactionSummaryModel()
        assertFalse(m.onUnreact())
    }
}
