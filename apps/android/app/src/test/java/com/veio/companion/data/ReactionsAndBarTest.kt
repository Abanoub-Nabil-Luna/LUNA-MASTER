package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EmojiReactionModelTest {

    @Test
    fun toggleAndCounts() {
        val r = EmojiReactionModel()
        assertTrue(r.toggle("m1", "user1", "👍"))
        assertTrue(r.toggle("m1", "user2", "👍"))
        assertTrue(r.toggle("m1", "user3", "❤️"))
        assertEquals(listOf(Pair("👍", 2), Pair("❤️", 1)), r.counts("m1"))
        assertEquals(3, r.totalFor("m1"))
    }

    @Test
    fun sameEmojiTogglesOff() {
        val r = EmojiReactionModel()
        r.toggle("m1", "u", "👍")
        assertTrue(r.toggle("m1", "u", "👍"))
        assertEquals(0, r.totalFor("m1"))
        assertNull(r.userReaction("m1", "u"))
    }

    @Test
    fun differentEmojiSwitches() {
        val r = EmojiReactionModel()
        r.toggle("m1", "u", "👍")
        assertTrue(r.toggle("m1", "u", "😂"))
        assertEquals("😂", r.userReaction("m1", "u"))
        assertEquals(1, r.totalFor("m1"))
    }

    @Test
    fun invalidEmojiRejected() {
        val r = EmojiReactionModel()
        assertFalse(r.toggle("m1", "u", "🎉"))
        assertFalse(r.toggle("", "u", "👍"))
        assertFalse(r.toggle("m1", "", "👍"))
    }

    @Test
    fun messagesIndependentAndClear() {
        val r = EmojiReactionModel()
        r.toggle("a", "u", "👍")
        r.toggle("b", "u", "❤️")
        assertEquals(1, r.totalFor("a"))
        r.clear("a")
        assertEquals(0, r.totalFor("a"))
        assertEquals(1, r.totalFor("b"))
    }
}

class ReactionBarModelTest {

    private val bar = ReactionBarModel(maxVisible = 3)

    @Test
    fun chipsCapped() {
        val chips = bar.chips(listOf(Pair("👍", 2), Pair("❤️", 1), Pair("😂", 1), Pair("😮", 1)), null)
        assertEquals(3, chips.size)
        assertFalse(chips.any { it.includesMe })
    }

    @Test
    fun mineBroughtIntoView() {
        val chips = bar.chips(listOf(Pair("👍", 5), Pair("❤️", 3), Pair("😂", 2), Pair("😢", 1)), "😢")
        assertEquals(3, chips.size)
        assertTrue(chips.any { it.emoji == "😢" && it.includesMe })
        assertFalse(chips.any { it.emoji == "😂" }) // الأخير استُبدل
    }

    @Test
    fun showBarRules() {
        assertFalse(bar.showBar(emptyList()))
        assertTrue(bar.showBar(listOf(Pair("👍", 1))))
    }

    @Test
    fun summaryText() {
        val chips = listOf(ReactionBarModel.Chip("👍", 2, false), ReactionBarModel.Chip("❤️", 1, true))
        assertEquals("👍 2 ❤️ 1 (3)", bar.summary(chips))
        assertEquals("", bar.summary(emptyList()))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badMaxThrows() {
        ReactionBarModel(maxVisible = 0)
    }
}
