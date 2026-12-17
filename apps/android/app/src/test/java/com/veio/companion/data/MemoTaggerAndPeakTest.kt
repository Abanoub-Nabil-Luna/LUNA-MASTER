package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceMemoTaggerTest {

    @Test
    fun tagRules() {
        val t = VoiceMemoTagger()
        assertTrue(t.tag("m1", "  مهم  "))
        assertEquals(listOf("مهم"), t.tagsOf("m1"))
        assertFalse(t.tag("m1", "مهم"))       // تكرار
        assertFalse(t.tag("m1", ""))          // فارغ
        assertFalse(t.tag("", "مهم"))         // معرف فارغ
        assertTrue(t.untag("m1", "مهم"))
        assertFalse(t.untag("m1", "مهم"))
        assertEquals(0, t.tagsOf("m1").size)
    }

    @Test
    fun tagCapAndLength() {
        val t = VoiceMemoTagger()
        assertTrue(t.tag("m", "و".repeat(24))) // يُقص للحد
        assertEquals(24, t.tagsOf("m")[0].length)
        repeat(5) { i -> t.tag("m2", "وسم" + i) }
        assertFalse(t.tag("m2", "وسم5")) // بلغ حد 5
        assertTrue(t.tag("m2", "وسم0"))  // موجود مسبقًا مقبول
    }

    @Test
    fun suggestionsAndLookup() {
        val t = VoiceMemoTagger()
        t.tag("m1", "مهم")
        val s = t.suggestFor("m1")
        assertFalse(s.contains("مهم"))
        assertTrue(s.contains("عاجل"))
        assertTrue(t.memosWithTag("مهم").contains("m1"))
        assertTrue(t.forget("m1"))
        assertFalse(t.forget("m1"))
        assertEquals(0, t.memoCount())
    }
}

class AudioPeakIndicatorTest {

    @Test
    fun sampleAndDecay() {
        val p = AudioPeakIndicator()
        assertTrue(p.sample(80))
        assertFalse(p.sample(101))
        assertFalse(p.sample(-1))
        assertEquals(80, p.peakValue())
        assertTrue(p.sample(50))
        assertEquals(80, p.peakValue()) // الذروة تبقى
        assertEquals(77, p.decay(3))
        assertEquals(0, p.decay(100).let { 0 }) // لا تقل عن صفر بعد الانحدار
    }

    @Test
    fun clipDetection() {
        val p = AudioPeakIndicator(clipStreakLimit = 3)
        assertTrue(p.sample(95))
        assertFalse(p.isClipping())
        assertTrue(p.sample(97))
        assertFalse(p.isClipping())
        assertTrue(p.sample(99))
        assertTrue(p.isClipping())
        assertEquals(3, p.clipStreakValue())
        assertTrue(p.sample(50)) // كسر السلسلة
        assertFalse(p.isClipping())
        p.reset()
        assertEquals(0, p.peakValue())
    }
}
