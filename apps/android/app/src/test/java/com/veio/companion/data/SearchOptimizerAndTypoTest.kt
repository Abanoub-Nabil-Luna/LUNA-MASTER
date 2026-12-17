package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SearchIndexOptimizerTest {

    @Test
    fun recordAndHits() {
        val o = SearchIndexOptimizer()
        assertTrue(o.record("فاتورة", 100))
        assertTrue(o.record("فاتورة", 200))
        assertTrue(o.record("فاتورة", 300))
        assertTrue(o.record("فاتورة", 400))
        assertEquals(4, o.hits("فاتورة"))
        assertEquals(0, o.hits("غير موجود"))
        assertFalse(o.record("   ", 1))
        assertFalse(o.record("ك".repeat(65), 1))
        assertEquals(1, o.size())
    }

    @Test
    fun popularAndStale() {
        val o = SearchIndexOptimizer()
        o.record("ساخن", 10); o.record("ساخن", 11); o.record("ساخن", 12)
        o.record("بارد", 10)
        assertEquals(listOf("ساخن"), o.popular(3))
        assertTrue(o.popular(2).contains("بارد") == false)
        o.record("قديم", 5)
        val staleList = o.stale(2000, 1000)
        assertTrue(staleList.contains("قديم"))
        assertEquals(1, o.prune(2000, 1000))
        assertEquals(0, o.hits("قديم"))
    }
}

class TypoTolerantSearchTest {

    private val vocab = setOf("رسالة", "مرفقات", "إعدادات", "بحث")

    @Test
    fun distanceBasics() {
        val t = TypoTolerantSearch()
        assertEquals(0, t.distance("كلمة", "كلمة"))
        assertEquals(1, t.distance("كلمة", "كتمة"))
        assertEquals(3, t.distance("", "abc"))
        assertEquals(2, t.distance("abc", ""))
    }

    @Test
    fun thresholds() {
        val t = TypoTolerantSearch()
        assertEquals(1, t.threshold("abc"))
        assertEquals(2, t.threshold("abcdxyz"))
        assertEquals(3, t.threshold("كلمة طويلة جدًا هنا"))
    }

    @Test
    fun closestSuggestions() {
        val t = TypoTolerantSearch()
        val s = t.closest("رسالت", vocab)
        assertTrue(s.contains("رسالة"))
        assertFalse(t.closest("", vocab).isNotEmpty())
        assertTrue(t.closest("رسالة", vocab).isEmpty()) // مطابقة تامة ليست اقتراحًا
        assertTrue(t.shouldSuggest("رسالت", vocab))
        assertFalse(t.shouldSuggest("zzzzzzzzz", vocab))
    }
}
