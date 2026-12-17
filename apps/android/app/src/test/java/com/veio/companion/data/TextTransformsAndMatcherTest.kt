package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SafeTextTransformsTest {

    private val t = SafeTextTransforms()

    @Test
    fun normalizeCollapses() {
        assertEquals("نص عادي", t.normalize("  نص   عادي\t"))
        assertEquals("بدون تحكم", t.normalize("بد\u0001ون تحكم"))
    }

    @Test
    fun truncateAtWord() {
        val long = "كلمة أولى ثانية ثالثة رابعة"
        val out = t.truncateAtWord(long, 15)
        assertTrue(out.endsWith("…"))
        assertTrue(out.length <= 16)
        assertEquals("قصير", t.truncateAtWord("قصير", 15))
    }

    @Test
    fun firstLine() {
        assertEquals("الأولى", t.firstLine("الأولى\nالثانية"))
        assertEquals("", t.firstLine(""))
    }

    @Test
    fun badgeSafe() {
        val b = t.safeForBadge("نص طويل جدًا للشارة هنا")
        assertTrue(b.length <= 13)
        assertEquals("قصير", t.safeForBadge("قصير"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun tinyMaxThrows() {
        t.truncateAtWord("نص", 3)
    }
}

class TolerantMatcherTest {

    private val m = TolerantMatcher()

    @Test
    fun prefixBeatsContains() {
        assertEquals(TolerantMatcher.Score.PREFIX, m.score("تقر", "تقرير"))
        assertEquals(TolerantMatcher.Score.CONTAINS, m.score("رير", "تقرير"))
        assertEquals(TolerantMatcher.Score.NONE, m.score("xyz", "تقرير"))
    }

    @Test
    fun hamzaAndTaaFold() {
        assertEquals(TolerantMatcher.Score.PREFIX, m.score("أحمد", "احمد"))
        assertEquals(TolerantMatcher.Score.PREFIX, m.score("مدرسه", "مدرسة"))
    }

    @Test
    fun fuzzySubsequence() {
        assertEquals(TolerantMatcher.Score.FUZZY, m.score("قير", "ت ق ر ي ر"))
        assertEquals(TolerantMatcher.Score.NONE, m.score("ترق", "تقرير"))
    }

    @Test
    fun bestPicksHighest() {
        val targets = listOf("غير ذي صلة", "تقرير المبيعات", "تقرير")
        assertEquals("تقرير", m.best("تقر", targets))
        assertNull(m.best("مفقود", targets))
    }

    @Test
    fun emptyQueries() {
        assertEquals(TolerantMatcher.Score.NONE, m.score("", "نص"))
        assertEquals(TolerantMatcher.Score.NONE, m.score("نص", ""))
    }
}
