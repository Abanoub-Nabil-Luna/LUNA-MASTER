package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للحفظ التلقائي وحارس الأخطاء. */
class DraftTypoTest {

    // ——— DraftAutoSaveModel ———

    @Test
    fun typingThenDebounceTriggersSave() {
        val m = DraftAutoSaveModel(debounceMillis = 1_000L)
        m.onKeystroke(0L, 10)
        assertFalse(m.shouldSaveNow(500L, 10))
        assertTrue(m.shouldSaveNow(1_000L, 10))
        assertEquals(DraftAutoSaveModel.State.SAVED, m.onSaved(1_000L, 10))
    }

    @Test
    fun keystrokeAfterSaveReschedules() {
        val m = DraftAutoSaveModel(debounceMillis = 1_000L)
        m.onKeystroke(0L, 10)
        m.onSaved(1_000L, 10)
        m.onKeystroke(2_000L, 12)
        assertFalse(m.shouldSaveNow(2_500L, 12))
        assertTrue(m.shouldSaveNow(3_000L, 12))
    }

    @Test
    fun unchangedDraftDoesNotSaveTwice() {
        val m = DraftAutoSaveModel(debounceMillis = 100L)
        m.onKeystroke(0L, 7)
        m.onSaved(200L, 7)
        assertFalse(m.shouldSaveNow(500L, 7))
    }

    @Test
    fun oversizedDraftGoesIdle() {
        val m = DraftAutoSaveModel(maxDraftChars = 5)
        assertEquals(DraftAutoSaveModel.State.IDLE, m.onKeystroke(0L, 50))
        assertFalse(m.shouldSaveNow(999L, 50))
    }

    @Test
    fun clearedResetsState() {
        val m = DraftAutoSaveModel(debounceMillis = 10L)
        m.onKeystroke(0L, 3)
        assertEquals(DraftAutoSaveModel.State.IDLE, m.onCleared(1L))
        assertFalse(m.shouldSaveNow(100L, 0))
        assertEquals("لا مسودة", m.statusText(0))
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeTimeRejected() {
        DraftAutoSaveModel().onKeystroke(-1L, 5)
    }

    // ——— TypoGuardModel ———

    @Test
    fun exactDictionaryWordNeedsNoSuggestion() {
        val g = TypoGuardModel()
        assertNull(g.suggest("لكن"))
    }

    @Test
    fun nearMissSuggestsCorrection() {
        val g = TypoGuardModel()
        assertEquals("لكن", g.suggest("لاكن"))
        assertEquals("هذا", g.suggest("هاذا"))
    }

    @Test
    fun shortWordIgnored() {
        val g = TypoGuardModel()
        assertNull(g.suggest("لا"))
    }

    @Test
    fun distanceComputedCorrectly() {
        val g = TypoGuardModel()
        assertEquals(0, g.editDistance("كتاب", "كتاب"))
        assertEquals(1, g.editDistance("كتاب", "قطاب"))
        assertEquals(3, g.editDistance("كتب", "مكتبات"))
    }

    @Test
    fun correctTextAppliesAndCounts() {
        val g = TypoGuardModel()
        val (fixed, n) = g.correctText("شكرا على المساعدة لاكن تأخرت")
        assertEquals(2, n)
        assertTrue(fixed.contains("شكرًا"))
        assertTrue(fixed.contains("لكن"))
    }

    @Test
    fun unknownWordStaysUntouched() {
        val g = TypoGuardModel()
        val (fixed, n) = g.correctText("كلمة غريبة تمامًا زيكسلنو")
        assertEquals(0, n)
        assertEquals("كلمة غريبة تمامًا زيكسلنو", fixed)
    }

    @Test(expected = IllegalArgumentException::class)
    fun zeroDistanceRejected() {
        TypoGuardModel(maxDistance = 0)
    }
}
