package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لمقياس العبارة ودمج جهات الاتصال. */
class MergePassTest {

    // ——— PassphraseMeterModel ———

    @Test
    fun emptyAndWeak() {
        val m = PassphraseMeterModel()
        assertEquals(0, m.score(""))
        assertEquals(0, m.score("123456"))
        assertEquals("ضعيفة جدًا", m.label(0))
    }

    @Test
    fun strongPassphraseScores4() {
        val m = PassphraseMeterModel()
        val s = m.score("ثلج-صقر-مفتاح-7Kx!")
        assertTrue(s >= 3)
        assertTrue(m.acceptable("ثلج-صقر-مفتاح-7Kx!"))
    }

    @Test
    fun commonWordPenalized() {
        val m = PassphraseMeterModel()
        val withCommon = m.score("password!123456789")
        val without = m.score("zqxjwv!123456789")
        assertTrue(without > withCommon)
        assertTrue(m.advice("password!123456789").any { it.contains("شائعة") })
    }

    @Test
    fun repeatedPatternPenalized() {
        val m = PassphraseMeterModel()
        assertTrue(m.score("abcdabcd") < m.score("abcdx7Yz!"))
    }

    // ——— ContactMergeModel ———

    @Test
    fun phoneNormalizationVariants() {
        val m = ContactMergeModel()
        assertEquals("201001234567", m.normalizePhone("+20 100 123 4567"))
        assertEquals("201001234567", m.normalizePhone("01001234567"))
        assertEquals("201001234567", m.normalizePhone("00201001234567"))
        assertEquals("", m.normalizePhone("abc"))
    }

    @Test
    fun nameNormalizationArabic() {
        val m = ContactMergeModel()
        assertEquals("احمد محمد", m.normalizeName("أحمد  مُحَمَّد"))
        assertEquals("فاطمه", m.normalizeName("فاطمة"))
    }

    @Test
    fun similarityRange() {
        val m = ContactMergeModel()
        assertEquals(1.0, m.nameSimilarity("احمد", "أحمد"), 0.0001)
        assertTrue(m.nameSimilarity("احمد سمير", "احمد سعير") > 0.7)
        assertTrue(m.nameSimilarity("احمد", "زهرة") < 0.5)
    }

    @Test
    fun mergeRequiresSamePhoneAndSimilarName() {
        val m = ContactMergeModel()
        assertTrue(m.shouldMerge("أحمد سمير", "01001234567", "احمد سعير", "+20 100 123 4567"))
        assertFalse(m.shouldMerge("أحمد", "01001234567", "زهرة", "01001234567"))
        assertFalse(m.shouldMerge("أحمد سمير", "01001234567", "احمد سعير", "01111111111"))
    }

    @Test
    fun suggestionTextFormat() {
        val m = ContactMergeModel()
        assertTrue(m.suggestionText(" أحمد ", "سارة ").contains("أحمد و سارة"))
    }
}
