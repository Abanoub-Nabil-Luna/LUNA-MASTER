package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EmojiSuggestionModelTest {

    @Test
    fun suggestKnown() {
        val e = EmojiSuggestionModel()
        assertEquals(listOf("🙏", "😊"), e.suggest("شكرًا"))
        assertTrue(e.suggest("غير معروف").isEmpty())
        assertTrue(e.suggest("  ").isEmpty())
    }

    @Test
    fun learnReorders() {
        val e = EmojiSuggestionModel()
        e.learn("😊")
        assertEquals(listOf("😊", "🙏"), e.suggest("شكرًا"))
        e.learn("🙏")
        assertEquals(listOf("🙏", "😊"), e.suggest("شكرًا"))
        assertFalse(e.learn(""))
        e.reset()
        assertEquals(listOf("🙏", "😊"), e.suggest("شكرًا"))
    }

    @Test
    fun addMappingRules() {
        val e = EmojiSuggestionModel()
        assertTrue(e.addMapping("نوم", listOf("😴", "🛌")))
        assertEquals(listOf("😴", "🛌"), e.suggest("نوم"))
        assertFalse(e.addMapping("شكرًا", listOf("👌"))) // موجود
        assertFalse(e.addMapping("", listOf("👌")))
        assertFalse(e.addMapping("فراغ", emptyList()))
        assertTrue(e.knownWords().contains("نوم"))
    }
}

class ReactionPaletteModelTest {

    @Test
    fun reactSwitchAndCounts() {
        val p = ReactionPaletteModel()
        assertTrue(p.react("m1", "👍", "u1"))
        assertEquals(mapOf("👍" to 1), p.counts("m1"))
        assertTrue(p.react("m1", "❤️", "u1")) // تبديل
        assertEquals(mapOf("❤️" to 1), p.counts("m1"))
        assertTrue(p.react("m1", "❤️", "u2"))
        assertEquals(2, p.total("m1"))
        assertEquals("❤️", p.myReaction("m1", "u1"))
        assertNull(p.myReaction("m1", "u3"))
    }

    @Test
    fun validationAndClear() {
        val p = ReactionPaletteModel()
        assertFalse(p.react("m1", "🤖", "u1")) // خارج اللوحة
        assertFalse(p.react("", "👍", "u1"))
        assertFalse(p.react("m1", "👍", ""))
        assertFalse(p.clear("ghost", "u1"))
        assertTrue(p.react("m1", "😂", "u1"))
        assertTrue(p.clear("m1", "u1"))
        assertEquals(0, p.total("m1"))
        assertTrue(p.counts("m1").isEmpty())
        assertTrue(p.counts("ghost").isEmpty())
    }
}
