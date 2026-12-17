package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لبوابة الترجمة وشريط القفز. */
class TranslateJumpTest {

    // ——— MessageTranslationGateModel ———

    @Test
    fun eligibleByLengthOnly() {
        val g = MessageTranslationGateModel(maxSourceChars = 100)
        assertTrue(g.eligible("نص عادي"))
        assertFalse(g.eligible("   "))
        assertFalse(g.eligible("س".repeat(101)))
    }

    @Test
    fun buttonHiddenAfterResultStored() {
        val g = MessageTranslationGateModel()
        assertTrue(g.showTranslateButton("m1", "نص"))
        g.storeResult("m1", "ترجمة")
        assertFalse(g.showTranslateButton("m1", "نص"))
        assertEquals("ترجمة", g.translatedOf("m1"))
    }

    @Test
    fun cacheCapEvictsEldest() {
        val g = MessageTranslationGateModel(cacheCap = 2)
        g.storeResult("a", "1")
        g.storeResult("b", "2")
        g.storeResult("c", "3")
        assertNull(g.translatedOf("a"))
        assertEquals("2", g.translatedOf("b"))
    }

    @Test
    fun dismissRemovesResult() {
        val g = MessageTranslationGateModel()
        g.storeResult("m", "نص مترجم")
        assertTrue(g.dismiss("m"))
        assertFalse(g.dismiss("m"))
        assertTrue(g.showTranslateButton("m", "نص"))
    }

    @Test
    fun privacyNoteMentionsExplicitTap() {
        val g = MessageTranslationGateModel()
        assertTrue(g.privacyNote().contains("بنقرة صريحة"))
    }

    // ——— UnreadJumpBarModel ———

    @Test
    fun visibleOnlyWithUnread() {
        val j = UnreadJumpBarModel()
        j.setUnreadAbove(0)
        assertNull(j.text())
        j.setUnreadAbove(12)
        assertEquals("↑ 12 غير مقروءة", j.text())
    }

    @Test
    fun jumpStepsRoundedUp() {
        val j = UnreadJumpBarModel(jumpStep = 20)
        j.setUnreadAbove(41)
        assertEquals(3, j.jumpStepsNeeded())
    }

    @Test
    fun jumpOnceDecrements() {
        val j = UnreadJumpBarModel(jumpStep = 10)
        j.setUnreadAbove(25)
        assertEquals(90, j.jumpOnce(100))   // 100-10
        assertEquals(80, j.jumpOnce(90))
        assertEquals(75, j.jumpOnce(80))    // آخر 5 فقط
        assertEquals(0, j.jumpStepsNeeded())
    }

    @Test
    fun negativeIndexRejected() {
        val j = UnreadJumpBarModel()
        var threw = false
        try { j.jumpOnce(-1) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }
}
